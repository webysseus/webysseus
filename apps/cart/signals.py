from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from .services import merge_guest_cart


@receiver(user_logged_in)
def merge_cart_after_login(sender, request, user, **kwargs):
    """
    This signal works with Django login and authentication
    providers that send Django's user_logged_in signal.
    """

    if request is None:
        return

    merge_guest_cart(
        request=request,
        user=user,
    )