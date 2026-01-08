from django.apps import AppConfig


class PaymentsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "payments"

    def ready(self):
        import sys
        # Only seed when running the server, not during migrations
        if 'runserver' in sys.argv:
            from django.db.utils import OperationalError, ProgrammingError
            from .seed import seed_test_merchant

            try:
                seed_test_merchant()
            except (OperationalError, ProgrammingError):
                # Database might not be ready yet (during migrations)
                pass
