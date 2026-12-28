import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from .models import Notification


logger = logging.getLogger(__name__)


def _send_notification_email(notification_id):
    """
    Send an email after the database transaction has committed.

    Email failures are recorded but do not roll back business operations.
    """
    notification = (
        Notification.objects
        .select_related("user")
        .filter(pk=notification_id)
        .first()
    )

    if notification is None:
        return

    email = notification.user.email

    if not email:
        return

    try:
        sent_count = send_mail(
            subject=notification.title,
            message=notification.message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )

        if sent_count:
            notification.email_sent_at = timezone.now()
            notification.email_error = ""
        else:
            notification.email_error = "ایمیل توسط backend ارسال نشد."

        notification.save(
            update_fields=["email_sent_at", "email_error"]
        )

    except Exception as exc:
        logger.exception(
            "Could not send notification email. Notification ID: %s",
            notification_id,
        )

        Notification.objects.filter(pk=notification_id).update(
            email_error=str(exc)[:2000]
        )


def notify_customer(
    *,
    user,
    title,
    message,
    category=Notification.Category.SYSTEM,
    target_url="",
    idempotency_key=None,
    send_email=True,
):
    """
    Create an in-app notification and optionally send an email.

    The idempotency key prevents duplicate notifications for the same event.
    """
    if not user or not user.is_active:
        return None

    notification, created = Notification.objects.get_or_create(
        idempotency_key=idempotency_key,
        defaults={
            "user": user,
            "title": title,
            "message": message,
            "category": category,
            "target_url": target_url,
        },
    ) if idempotency_key else (
        Notification.objects.create(
            user=user,
            title=title,
            message=message,
            category=category,
            target_url=target_url,
        ),
        True,
    )

    if created and send_email:
        transaction.on_commit(
            lambda: _send_notification_email(notification.pk)
        )

    return notification