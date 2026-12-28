from datetime import timedelta

from django.conf import settings
from django.core import signing
from django.core.mail import send_mail
from django.utils import timezone

from .models import User


EMAIL_VERIFICATION_MAX_AGE = 60 * 60 * 24

EMAIL_VERIFICATION_COOLDOWN = timedelta(seconds=60)

EMAIL_VERIFICATION_SALT = "webysseus.email-verification.v1"


def create_email_verification_token(user):

    return signing.dumps(
        {
            "user_id": user.pk,
            "email": user.email,
        },
        salt=EMAIL_VERIFICATION_SALT,
    )


def send_verification_email(user):

    if not user.email:
        return False

    if user.email_verified:
        return False

    now = timezone.now()

    if user.email_verification_sent_at:
        elapsed = now - user.email_verification_sent_at

        if elapsed < EMAIL_VERIFICATION_COOLDOWN:
            return False

    token = create_email_verification_token(user)

    verification_url = (
        f"{settings.PUBLIC_SITE_URL.rstrip('/')}"
        f"/account/email/verify/{token}/"
    )

    subject = "Verify your Webysseus email address"

    message = (
        f"Hello {user.display_name or user.email},\n\n"
        "Please verify your email address by opening this link:\n\n"
        f"{verification_url}\n\n"
        "This link expires in 24 hours.\n\n"
        "If you did not create this account, you can ignore this message."
    )

    user.email_verification_sent_at = now
    user.save(update_fields=["email_verification_sent_at"])

    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
    except Exception:
        user.email_verification_sent_at = None
        user.save(update_fields=["email_verification_sent_at"])
        raise

    return True


def verify_email_token(token):

    try:
        payload = signing.loads(
            token,
            salt=EMAIL_VERIFICATION_SALT,
            max_age=EMAIL_VERIFICATION_MAX_AGE,
        )

        user = User.objects.get(
            pk=payload["user_id"],
            email__iexact=payload["email"],
        )

    except (
        signing.BadSignature,
        signing.SignatureExpired,
        User.DoesNotExist,
        KeyError,
        TypeError,
    ):
        return False, None

    if not user.email:
        return False, None

    if user.email_verified:
        return True, user

    user.email_verified = True
    user.save(update_fields=["email_verified"])

    return True, user