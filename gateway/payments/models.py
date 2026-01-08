import uuid
from django.db import models
from django.utils import timezone

class Merchant(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True, max_length=255)

    api_key = models.CharField(
        max_length=64,
        unique=True
    )

    api_secret = models.CharField(
        max_length=64
    )

    webhook_url = models.TextField(
        blank=True,
        null=True
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "merchants"

    def __str__(self):
        return self.email

class Order(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=64
    )

    merchant = models.ForeignKey(
        Merchant,
        on_delete=models.CASCADE,
        related_name="orders"
    )

    amount = models.IntegerField()
    currency = models.CharField(max_length=3, default="INR")

    receipt = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    notes = models.JSONField(
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        default="created"
    )

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "orders"
        indexes = [
            models.Index(fields=["merchant"]),
        ]

    def __str__(self):
        return self.id

class Payment(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=64
    )

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="payments"
    )

    merchant = models.ForeignKey(
        Merchant,
        on_delete=models.CASCADE,
        related_name="payments"
    )

    amount = models.IntegerField()
    currency = models.CharField(max_length=3, default="INR")

    method = models.CharField(max_length=20)

    status = models.CharField(
        max_length=20,
        default="processing"
    )

    # UPI fields
    vpa = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    # Card fields (safe storage)
    card_network = models.CharField(
        max_length=20,
        blank=True,
        null=True
    )

    card_last4 = models.CharField(
        max_length=4,
        blank=True,
        null=True
    )

    # Error info
    error_code = models.CharField(
        max_length=50,
        blank=True,
        null=True
    )

    error_description = models.TextField(
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "payments"
        indexes = [
            models.Index(fields=["order"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return self.id
