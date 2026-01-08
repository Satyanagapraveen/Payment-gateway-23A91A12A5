import uuid
from django.utils import timezone
from .models import Merchant


TEST_MERCHANT_ID = uuid.UUID("550e8400-e29b-41d4-a716-446655440000")


def seed_test_merchant():
    """
    Seeds the test merchant required for automated evaluation.
    If the merchant already exists, it safely skips creation.
    """

    if Merchant.objects.filter(email="test@example.com").exists():
        return

    Merchant.objects.create(
        id=TEST_MERCHANT_ID,
        name="Test Merchant",
        email="test@example.com",
        api_key="key_test_abc123",
        api_secret="secret_test_xyz789",
        created_at=timezone.now(),
    )
