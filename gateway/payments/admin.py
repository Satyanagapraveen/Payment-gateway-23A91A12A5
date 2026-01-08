from django.contrib import admin
from .models import Merchant, Order, Payment

admin.site.register(Merchant)
admin.site.register(Order)
admin.site.register(Payment)
