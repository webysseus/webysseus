from uuid import uuid4

from django.utils import timezone
from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models
from django.conf import settings
from django.db.models import Q

class WebysseusUserManager(UserManager):
    

    def create_user(
        self,
        username=None,
        email=None,
        phone_number=None,
        password=None,
        **extra_fields,
    ):

        if not email and not phone_number:
            raise ValueError(
                "A user must have an email address "
                "or a phone number."
            )

        if email:
            email = self.normalize_email(email.strip())

        if phone_number:
            phone_number = phone_number.strip()

        if not username:
            username = uuid4().hex

        user = self.model(
            username=username,
            email=email,
            phone_number=phone_number,
            **extra_fields,
        )

        user.set_password(password)

        user.save(using=self._db)

        return user

    def create_superuser(
        self,
        username=None,
        email=None,
        phone_number=None,
        password=None,
        **extra_fields,
    ):

        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("A superuser must have is_staff=True.")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError(
                "A superuser must have is_superuser=True."
            )

        return self.create_user(
            username=username,
            email=email,
            phone_number=phone_number,
            password=password,
            **extra_fields,
        )


class User(AbstractUser):
    email = models.EmailField(
        unique=True,
        blank=True,
        null=True,
        verbose_name="Email address",
    )

    phone_number = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
        null=True,
        verbose_name="Phone number",
    )

    display_name = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="Display name",
    )
    
    email_verified = models.BooleanField(
        default=False,
        help_text="Whether the user has verified ownership of their email.",
    )

    email_verification_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the last email verification message was sent.",
    )

    objects = WebysseusUserManager()

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"

    def __str__(self):

        return (
            self.display_name
            or self.email
            or self.phone_number
            or self.username
        )


class PhoneOTPChallenge(models.Model):

    phone_number = models.CharField(
        max_length=20,
        db_index=True,
        verbose_name="Phone number",
    )

    code_digest = models.CharField(
        max_length=64,
        verbose_name="OTP digest",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Created at",
    )

    expires_at = models.DateTimeField(
        verbose_name="Expiration time",
    )

    attempts = models.PositiveSmallIntegerField(
        default=0,
        verbose_name="Verification attempts",
    )

    consumed_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="Used at",
    )

    class Meta:
        verbose_name = "Phone verification challenge"
        verbose_name_plural = "Phone verification challenges"

        indexes = [
            models.Index(
                fields=["phone_number", "created_at"],
                name="accounts_otp_phone_created_idx",
            ),
        ]

    @property
    def is_expired(self):

        return timezone.now() >= self.expires_at

    @property
    def is_consumed(self):

        return self.consumed_at is not None

    def __str__(self):
        return f"OTP challenge for {self.phone_number}"

class CustomerAddress(models.Model):
    """
    A customer's saved delivery address.

    Each address belongs to exactly one user.
    A customer can have multiple addresses, but only one default address.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="addresses",
    )

    recipient_name = models.CharField(max_length=150)
    recipient_phone = models.CharField(max_length=20)

    province = models.CharField(max_length=100)
    city = models.CharField(max_length=100)

    address_line = models.CharField(
        max_length=500,
        help_text="Street, neighborhood and main address.",
    )

    alley = models.CharField(max_length=150, blank=True)
    building_number = models.CharField(max_length=30, blank=True)
    unit = models.CharField(max_length=30, blank=True)

    postal_code = models.CharField(max_length=10)

    additional_notes = models.CharField(max_length=300, blank=True)

    is_default = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_default", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=Q(is_default=True),
                name="one_default_address_per_user",
            ),
        ]

    def __str__(self):
        return f"{self.recipient_name} - {self.city}"