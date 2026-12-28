from django.apps import AppConfig


class CartConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.cart"
    verbose_name = "سبد خرید"

    def ready(self):
        # Register login signals so guest carts can be merged
        # into the customer's account after authentication.
        import apps.cart.signals  # noqa: F401