import hashlib
import hmac
import re
import secrets

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from .models import PhoneOTPChallenge
from .phone import normalize_phone_number
from .sms import send_sms


OTP_LENGTH = 6

OTP_EXPIRATION_MINUTES = 5

OTP_MAX_ATTEMPTS = 5

OTP_RESEND_COOLDOWN_SECONDS = 60

OTP_MAX_REQUESTS_PER_HOUR = 5


class OTPError(Exception):
    """Base exception for OTP operations."""


class OTPRateLimitError(OTPError):
    """Raised when an OTP request limit is exceeded."""


class OTPDeliveryError(OTPError):
    """Raised when SMS delivery fails."""


def generate_otp() -> str:

    return f"{secrets.randbelow(10 ** OTP_LENGTH):0{OTP_LENGTH}d}"


def calculate_otp_digest(phone_number: str, code: str) -> str:

    message = (
        f"webysseus-phone-otp:v1:{phone_number}:{code}"
    ).encode("utf-8")

    secret = settings.SECRET_KEY.encode("utf-8")

    return hmac.new(
        secret,
        message,
        hashlib.sha256,
    ).hexdigest()


def request_phone_otp(phone_number: str) -> PhoneOTPChallenge:

    normalized_phone = normalize_phone_number(phone_number)

    now = timezone.now()

    one_hour_ago = now - timedelta(hours=1)

    cooldown_start = now - timedelta(
        seconds=OTP_RESEND_COOLDOWN_SECONDS
    )
    with transaction.atomic():

        recent_requests = PhoneOTPChallenge.objects.filter(
            phone_number=normalized_phone,
            created_at__gte=one_hour_ago,
        ).count()

        if recent_requests >= OTP_MAX_REQUESTS_PER_HOUR:
            raise OTPRateLimitError(
                "Too many OTP requests. Try again later."
            )

        recently_requested = PhoneOTPChallenge.objects.filter(
            phone_number=normalized_phone,
            created_at__gte=cooldown_start,
        ).exists()

        if recently_requested:
            raise OTPRateLimitError(
                "Please wait before requesting another code."
            )

        PhoneOTPChallenge.objects.filter(
            phone_number=normalized_phone,
            consumed_at__isnull=True,
        ).update(consumed_at=now)

        code = generate_otp()

        challenge = PhoneOTPChallenge.objects.create(
            phone_number=normalized_phone,
            code_digest=calculate_otp_digest(
                normalized_phone,
                code,
            ),
            expires_at=now + timedelta(
                minutes=OTP_EXPIRATION_MINUTES
            ),
        )

    message = (
        f"Your Webysseus verification code is {code}. "
        f"It expires in {OTP_EXPIRATION_MINUTES} minutes."
    )

    try:
        send_sms(normalized_phone, message)

    except Exception as exc:
        PhoneOTPChallenge.objects.filter(
            pk=challenge.pk,
            consumed_at__isnull=True,
        ).update(consumed_at=timezone.now())

        raise OTPDeliveryError(
            "Unable to deliver the verification code."
        ) from exc

    return challenge

def verify_phone_otp(phone_number: str, code: str) -> bool:
    
    try:
        normalized_phone = normalize_phone_number(phone_number)

    except ValueError:
        return False

    if not isinstance(code, str):
        return False

    code = code.translate(
        str.maketrans(
            "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
            "01234567890123456789",
        )
    )

    if not re.fullmatch(r"\d{6}", code):
        return False

    now = timezone.now()

    challenge = (
        PhoneOTPChallenge.objects.filter(
            phone_number=normalized_phone,
            consumed_at__isnull=True,
        )
        .order_by("-created_at")
        .first()
    )

    if challenge is None:
        return False

    if challenge.expires_at <= now:
        PhoneOTPChallenge.objects.filter(
            pk=challenge.pk,
            consumed_at__isnull=True,
        ).update(consumed_at=now)

        return False

    if challenge.attempts >= OTP_MAX_ATTEMPTS:
        return False

    expected_digest = calculate_otp_digest(
        normalized_phone,
        code,
    )

    is_valid = hmac.compare_digest(
        challenge.code_digest,
        expected_digest,
    )

    if not is_valid:
        PhoneOTPChallenge.objects.filter(
            pk=challenge.pk,
            consumed_at__isnull=True,
            attempts__lt=OTP_MAX_ATTEMPTS,
            expires_at__gt=now,
        ).update(
            attempts=F("attempts") + 1
        )

        return False

    updated = PhoneOTPChallenge.objects.filter(
        pk=challenge.pk,
        consumed_at__isnull=True,
        attempts__lt=OTP_MAX_ATTEMPTS,
        expires_at__gt=now,
    ).update(
        consumed_at=now
    )

    return updated == 1