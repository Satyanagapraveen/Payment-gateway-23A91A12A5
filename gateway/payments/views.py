from datetime import datetime
import os
import random
import time

from django.db import connection
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .auth import authenticate_merchant
from .models import Merchant, Order, Payment
from .utils import generate_order_id, generate_payment_id
from .validators import (
    is_valid_vpa,
    is_valid_card_number,
    detect_card_network,
    is_valid_expiry,
)
from .services import process_payment

def create_payment_logic(request, merchant):
    data = request.data

    order_id = data.get("order_id")
    method = data.get("method")

    if not order_id or not method:
        return Response(
            {
                "error": {
                    "code": "BAD_REQUEST_ERROR",
                    "description": "order_id and method are required"
                }
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    # Validate order belongs to merchant
    try:
        order = Order.objects.get(id=order_id, merchant=merchant)
    except Order.DoesNotExist:
        return Response(
            {
                "error": {
                    "code": "NOT_FOUND_ERROR",
                    "description": "Order not found"
                }
            },
            status=status.HTTP_404_NOT_FOUND
        )

    # ---------------- UPI ----------------
    if method == "upi":
        vpa = data.get("vpa")
        if not vpa or not is_valid_vpa(vpa):
            return Response(
                {
                    "error": {
                        "code": "INVALID_VPA",
                        "description": "VPA format invalid"
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        card_network = None
        card_last4 = None

    # ---------------- CARD ----------------
    elif method == "card":
        card = data.get("card")
        if not card:
            return Response(
                {
                    "error": {
                        "code": "INVALID_CARD",
                        "description": "Card details missing"
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        number = card.get("number")
        expiry_month = card.get("expiry_month")
        expiry_year = card.get("expiry_year")

        if not number or not is_valid_card_number(number):
            return Response(
                {
                    "error": {
                        "code": "INVALID_CARD",
                        "description": "Card validation failed"
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if not is_valid_expiry(expiry_month, expiry_year):
            return Response(
                {
                    "error": {
                        "code": "EXPIRED_CARD",
                        "description": "Card expiry date invalid"
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        card_network = detect_card_network(number)
        card_last4 = number.replace(" ", "").replace("-", "")[-4:]
        vpa = None

    else:
        return Response(
            {
                "error": {
                    "code": "BAD_REQUEST_ERROR",
                    "description": "Invalid payment method"
                }
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    # Generate unique payment ID
    while True:
        payment_id = generate_payment_id()
        if not Payment.objects.filter(id=payment_id).exists():
            break

    # Create payment (status = processing)
    payment = Payment.objects.create(
        id=payment_id,
        order=order,
        merchant=merchant,
        amount=order.amount,
        currency=order.currency,
        method=method,
        status="processing",
        vpa=vpa,
        card_network=card_network,
        card_last4=card_last4,
    )

    # ---------------- ASYNC PAYMENT PROCESSING ----------------
    import threading
    
    def process_payment_async(payment_id, method):
        import django
        django.db.connection.close()
        
        test_mode = os.getenv("TEST_MODE", "false").lower() == "true"
        
        if test_mode:
            success = os.getenv("TEST_PAYMENT_SUCCESS", "true").lower() == "true"
            delay_ms = int(os.getenv("TEST_PROCESSING_DELAY", "1000"))
            time.sleep(delay_ms / 1000)
        else:
            if method == "upi":
                success = random.random() < 0.90
            else:
                success = random.random() < 0.95
            time.sleep(random.randint(5, 10))
        
        # Re-fetch payment in this thread
        p = Payment.objects.get(id=payment_id)
        if success:
            p.status = "success"
        else:
            p.status = "failed"
            p.error_code = "PAYMENT_FAILED"
            p.error_description = "Payment processing failed"
        p.save()
    
    # Start background thread
    thread = threading.Thread(target=process_payment_async, args=(payment.id, method))
    thread.start()

    # ---------------- RESPONSE (returns immediately with processing) ----------------
    response = {
        "id": payment.id,
        "order_id": order.id,
        "amount": payment.amount,
        "currency": payment.currency,
        "method": payment.method,
        "status": payment.status,
        "created_at": payment.created_at.isoformat().replace("+00:00", "Z"),
    }

    if method == "upi":
        response["vpa"] = vpa
    else:
        response["card_network"] = card_network
        response["card_last4"] = card_last4

    return Response(response, status=status.HTTP_201_CREATED)


# ---------------------------
# HEALTH CHECK
# ---------------------------
@api_view(['GET'])
def health_check(request):
    try:
        connection.ensure_connection()
        db_status = "connected"
    except Exception:
        db_status = "disconnected"

    return Response({
        "status": "healthy",
        "database": db_status,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    })


# ---------------------------
# TEST MERCHANT
# ---------------------------
@api_view(['GET'])
def test_merchant(request):
    try:
        merchant = Merchant.objects.get(email="test@example.com")
    except Merchant.DoesNotExist:
        return Response(
            {
                "error": {
                    "code": "NOT_FOUND_ERROR",
                    "description": "Test merchant not found"
                }
            },
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(
        {
            "id": str(merchant.id),
            "email": merchant.email,
            "api_key": merchant.api_key,
            "seeded": True
        },
        status=status.HTTP_200_OK
    )


# ---------------------------
# CREATE ORDER
# ---------------------------
@api_view(['POST'])
@authenticate_merchant
def create_order(request):
    merchant = request.merchant
    data = request.data

    amount = data.get("amount")
    if not isinstance(amount, int) or amount < 100:
        return Response(
            {
                "error": {
                    "code": "BAD_REQUEST_ERROR",
                    "description": "amount must be at least 100"
                }
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    currency = data.get("currency", "INR")
    receipt = data.get("receipt")
    notes = data.get("notes")

    while True:
        order_id = generate_order_id()
        if not Order.objects.filter(id=order_id).exists():
            break

    order = Order.objects.create(
        id=order_id,
        merchant=merchant,
        amount=amount,
        currency=currency,
        receipt=receipt,
        notes=notes,
        status="created"
    )

    return Response(
        {
            "id": order.id,
            "merchant_id": str(merchant.id),
            "amount": order.amount,
            "currency": order.currency,
            "receipt": order.receipt,
            "notes": order.notes or {},
            "status": order.status,
            "created_at": order.created_at.isoformat().replace("+00:00", "Z")
        },
        status=status.HTTP_201_CREATED
    )


# ---------------------------
# GET ORDER (AUTH)
# ---------------------------
@api_view(['GET'])
@authenticate_merchant
def get_order(request, order_id):
    merchant = request.merchant

    try:
        order = Order.objects.get(id=order_id, merchant=merchant)
    except Order.DoesNotExist:
        return Response(
            {
                "error": {
                    "code": "NOT_FOUND_ERROR",
                    "description": "Order not found"
                }
            },
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(
        {
            "id": order.id,
            "merchant_id": str(order.merchant.id),
            "amount": order.amount,
            "currency": order.currency,
            "receipt": order.receipt,
            "notes": order.notes or {},
            "status": order.status,
            "created_at": order.created_at.isoformat().replace("+00:00", "Z"),
            "updated_at": order.updated_at.isoformat().replace("+00:00", "Z"),
        },
        status=status.HTTP_200_OK
    )


# ---------------------------
# CREATE PAYMENT (AUTH)
# ---------------------------
@api_view(['GET', 'POST'])
@authenticate_merchant
def payments_handler(request):
    merchant = request.merchant

    # ---------------- LIST PAYMENTS ----------------
    if request.method == 'GET':
        payments = Payment.objects.filter(
            merchant=merchant
        ).order_by('-created_at')

        response = []
        for payment in payments:
            item = {
                "id": payment.id,
                "order_id": payment.order.id,
                "amount": payment.amount,
                "currency": payment.currency,
                "method": payment.method,
                "status": payment.status,
                "created_at": payment.created_at.isoformat().replace("+00:00", "Z"),
            }

            if payment.method == "upi":
                item["vpa"] = payment.vpa
            else:
                item["card_network"] = payment.card_network
                item["card_last4"] = payment.card_last4

            response.append(item)

        return Response(response, status=status.HTTP_200_OK)

    # ---------------- CREATE PAYMENT ----------------
    if request.method == 'POST':
        # ⬇️ MOVE YOUR EXISTING create_payment LOGIC HERE ⬇️
        return create_payment_logic(request, merchant)


# ---------------------------
# CREATE PAYMENT (PUBLIC)
# ---------------------------
@api_view(['POST'])
def create_payment_public(request):
    data = request.data

    order_id = data.get("order_id")
    if not order_id:
        return Response(
            {
                "error": {
                    "code": "BAD_REQUEST_ERROR",
                    "description": "order_id is required"
                }
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        order = Order.objects.get(id=order_id)
    except Order.DoesNotExist:
        return Response(
            {
                "error": {
                    "code": "NOT_FOUND_ERROR",
                    "description": "Order not found"
                }
            },
            status=status.HTTP_404_NOT_FOUND
        )

    payment, error = process_payment(
        order=order,
        merchant=order.merchant,
        data=data
    )

    if error:
        return Response({"error": error}, status=status.HTTP_400_BAD_REQUEST)

    response = {
        "id": payment.id,
        "order_id": payment.order.id,
        "amount": payment.amount,
        "currency": payment.currency,
        "method": payment.method,
        "status": payment.status,
        "created_at": payment.created_at.isoformat().replace("+00:00", "Z"),
    }

    if payment.method == "upi":
        response["vpa"] = payment.vpa
    else:
        response["card_network"] = payment.card_network
        response["card_last4"] = payment.card_last4

    return Response(response, status=status.HTTP_201_CREATED)


# ---------------------------
# GET PAYMENT (AUTH)
# ---------------------------
@api_view(['GET'])
@authenticate_merchant
def get_payment(request, payment_id):
    merchant = request.merchant

    try:
        payment = Payment.objects.get(id=payment_id, merchant=merchant)
    except Payment.DoesNotExist:
        return Response(
            {
                "error": {
                    "code": "NOT_FOUND_ERROR",
                    "description": "Payment not found"
                }
            },
            status=status.HTTP_404_NOT_FOUND
        )

    response = {
        "id": payment.id,
        "order_id": payment.order.id,
        "amount": payment.amount,
        "currency": payment.currency,
        "method": payment.method,
        "status": payment.status,
        "created_at": payment.created_at.isoformat().replace("+00:00", "Z"),
        "updated_at": payment.updated_at.isoformat().replace("+00:00", "Z"),
    }

    if payment.method == "upi":
        response["vpa"] = payment.vpa
    else:
        response["card_network"] = payment.card_network
        response["card_last4"] = payment.card_last4

    return Response(response, status=status.HTTP_200_OK)


# ---------------------------
# GET ORDER (PUBLIC)
# ---------------------------
@api_view(['GET'])
def get_order_public(request, order_id):
    try:
        order = Order.objects.get(id=order_id)
    except Order.DoesNotExist:
        return Response(
            {
                "error": {
                    "code": "NOT_FOUND_ERROR",
                    "description": "Order not found"
                }
            },
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(
        {
            "id": order.id,
            "amount": order.amount,
            "currency": order.currency,
            "status": order.status,
        },
        status=status.HTTP_200_OK
    )


# ---------------------------
# GET PAYMENT STATUS (PUBLIC)
# ---------------------------
@api_view(['GET'])
def get_payment_public(request, payment_id):
    try:
        payment = Payment.objects.get(id=payment_id)
    except Payment.DoesNotExist:
        return Response(
            {
                "error": {
                    "code": "NOT_FOUND_ERROR",
                    "description": "Payment not found"
                }
            },
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(
        {
            "id": payment.id,
            "status": payment.status,
        },
        status=status.HTTP_200_OK
    )


# ---------------------------
# GET MERCHANT STATS (AUTH)
# ---------------------------
@api_view(['GET'])
@authenticate_merchant
def get_stats(request):
    merchant = request.merchant
    
    from django.db.models import Sum, Count
    
    # Get all payments for this merchant
    payments = Payment.objects.filter(merchant=merchant)
    
    total_transactions = payments.count()
    
    # Sum of successful payment amounts
    successful_payments = payments.filter(status="success")
    total_amount = successful_payments.aggregate(Sum('amount'))['amount__sum'] or 0
    
    # Calculate success rate
    if total_transactions > 0:
        success_count = successful_payments.count()
        success_rate = round((success_count / total_transactions) * 100, 1)
    else:
        success_rate = 0.0
    
    return Response(
        {
            "total_transactions": total_transactions,
            "total_amount": total_amount,
            "success_rate": success_rate,
        },
        status=status.HTTP_200_OK
    )

