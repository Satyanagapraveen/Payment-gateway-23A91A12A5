def process_payment(
    *,
    order,
    merchant,
    data,
):
    """
    Shared payment processing logic used by:
    - authenticated merchant API
    - public checkout API
    """

    from .models import Payment
    from .utils import generate_payment_id
    from .validators import (
        is_valid_vpa,
        is_valid_card_number,
        detect_card_network,
        is_valid_expiry,
    )
    import os
    import random
    import time

    method = data.get("method")

    # -------------------
    # VALIDATION
    # -------------------
    if method == "upi":
        vpa = data.get("vpa")
        if not vpa or not is_valid_vpa(vpa):
            return None, {
                "code": "INVALID_VPA",
                "description": "VPA format invalid"
            }

        card_network = None
        card_last4 = None

    elif method == "card":
        card = data.get("card")
        if not card:
            return None, {
                "code": "INVALID_CARD",
                "description": "Card details missing"
            }

        number = card.get("number")
        expiry_month = card.get("expiry_month")
        expiry_year = card.get("expiry_year")

        if not number or not is_valid_card_number(number):
            return None, {
                "code": "INVALID_CARD",
                "description": "Card validation failed"
            }

        if not is_valid_expiry(expiry_month, expiry_year):
            return None, {
                "code": "EXPIRED_CARD",
                "description": "Card expiry date invalid"
            }

        card_network = detect_card_network(number)
        card_last4 = number.replace(" ", "").replace("-", "")[-4:]
        vpa = None

    else:
        return None, {
            "code": "BAD_REQUEST_ERROR",
            "description": "Invalid payment method"
        }

    # -------------------
    # CREATE PAYMENT
    # -------------------
    while True:
        payment_id = generate_payment_id()
        if not Payment.objects.filter(id=payment_id).exists():
            break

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

    # -------------------
    # ASYNC PROCESSING
    # -------------------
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
            success = random.random() < (0.90 if method == "upi" else 0.95)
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

    return payment, None
