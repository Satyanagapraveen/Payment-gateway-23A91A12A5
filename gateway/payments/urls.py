from django.urls import path
from .views import (
    health_check,
    test_merchant,
    create_order,
    get_order,
    get_payment,
    create_payment_public,
    get_order_public,
    get_payment_public,
    payments_handler,
    get_stats
)

urlpatterns = [
    path('health', health_check),
    path('api/v1/test/merchant', test_merchant),

    # Orders
    path('api/v1/orders', create_order),
    path('api/v1/orders/<str:order_id>', get_order),
    path('api/v1/orders/<str:order_id>/public', get_order_public),

    # Stats
    path('api/v1/stats', get_stats),

    # Payments - Public routes BEFORE dynamic routes
    path('api/v1/payments/public', create_payment_public),
    
    # Payments - Authenticated routes
    path('api/v1/payments', payments_handler),
    path('api/v1/payments/<str:payment_id>', get_payment),
    path('api/v1/payments/<str:payment_id>/public', get_payment_public),
]

