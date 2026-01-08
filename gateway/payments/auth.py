from functools import wraps
from rest_framework.response import Response
from rest_framework import status
from .models import Merchant


def authenticate_merchant(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        api_key = request.headers.get("X-Api-Key")
        api_secret = request.headers.get("X-Api-Secret")

        if not api_key or not api_secret:
            return Response(
                {
                    "error": {
                        "code": "AUTHENTICATION_ERROR",
                        "description": "Invalid API credentials"
                    }
                },
                status=status.HTTP_401_UNAUTHORIZED
            )

        try:
            merchant = Merchant.objects.get(
                api_key=api_key,
                api_secret=api_secret,
                is_active=True
            )
        except Merchant.DoesNotExist:
            return Response(
                {
                    "error": {
                        "code": "AUTHENTICATION_ERROR",
                        "description": "Invalid API credentials"
                    }
                },
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Attach merchant to request for later use
        request.merchant = merchant

        return view_func(request, *args, **kwargs)

    return wrapper
