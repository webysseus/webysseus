from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Coupon(models.Model):

    class DiscountType(models.TextChoices):
        PERCENTAGE = "percentage", "درصدی"
        FIXED = "fixed", "مبلغ ثابت"

    code = models.CharField(
        "کد تخفیف",
        max_length=40,
        unique=True,
        db_index=True,
    )

    description = models.CharField(
        "توضیحات",
        max_length=250,
        blank=True,
    )

    discount_type = models.CharField(
        "نوع تخفیف",
        max_length=20,
        choices=DiscountType.choices,
    )

    discount_value = models.PositiveBigIntegerField(
        "مقدار تخفیف",
        validators=[MinValueValidator(1)],
    )

    minimum_subtotal_rial = models.PositiveBigIntegerField(
        "حداقل مبلغ خرید (ریال)",
        default=0,
    )

    maximum_discount_rial = models.PositiveBigIntegerField(
        "حداکثر تخفیف (ریال)",
        null=True,
        blank=True,
    )

    maximum_uses = models.PositiveIntegerField(
        "حداکثر استفاده کلی",
        null=True,
        blank=True,
    )

    maximum_uses_per_customer = models.PositiveIntegerField(
        "حداکثر استفاده برای هر مشتری",
        null=True,
        blank=True,
    )

    valid_from = models.DateTimeField("شروع اعتبار")
    valid_until = models.DateTimeField("پایان اعتبار")

    is_active = models.BooleanField(
        "فعال",
        default=True,
        db_index=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "کد تخفیف"
        verbose_name_plural = "کدهای تخفیف"

    def __str__(self):
        return self.code

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()

        if self.valid_until <= self.valid_from:
            raise ValidationError({
                "valid_until": "تاریخ پایان باید بعد از تاریخ شروع باشد."
            })

        if (
            self.discount_type == self.DiscountType.PERCENTAGE
            and self.discount_value > 100
        ):
            raise ValidationError({
                "discount_value": "تخفیف درصدی نمی‌تواند بیشتر از ۱۰۰ باشد."
            })

    def calculate_discount(self, subtotal_rial):
        """Calculate a discount using integer Rial amounts."""

        if subtotal_rial <= 0:
            return 0

        if self.discount_type == self.DiscountType.PERCENTAGE:
            discount = subtotal_rial * self.discount_value // 100

            if self.maximum_discount_rial is not None:
                discount = min(
                    discount,
                    self.maximum_discount_rial,
                )
        else:
            discount = self.discount_value

        return min(discount, subtotal_rial)