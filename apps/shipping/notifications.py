import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def send_shipment_notification(order, subject, message):
    """
    Send a customer notification without allowing email failure
    to undo a successfully saved shipment update.
    """
    email = order.user.email

    if not email:
        return

    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=getattr(
                settings,
                "DEFAULT_FROM_EMAIL",
                None,
            ),
            recipient_list=[email],
            fail_silently=False,
        )
    except Exception:
        logger.exception(
            "Shipment notification failed for order %s",
            order.order_number,
        )