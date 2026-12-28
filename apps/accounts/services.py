from uuid import uuid4

from django.contrib.auth import get_user_model
from django.db import transaction

from .otp import verify_phone_otp
from .phone import normalize_phone_number


def verify_phone_otp_and_get_user(
    phone_number: str,
    code: str,
):

    try:
        normalized_phone = normalize_phone_number(phone_number)

    except ValueError:
        return None

    User = get_user_model()

    with transaction.atomic():

        if not verify_phone_otp(normalized_phone, code):
            return None

        user, created = User.objects.get_or_create(
            phone_number=normalized_phone,
            defaults={
                "username": uuid4().hex,
            },
        )

        if not user.is_active:
            return None

        return user, created