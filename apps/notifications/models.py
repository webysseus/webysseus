from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Category(models.TextChoices):
        ORDER = "order", "سفارش"
        PAYMENT = "payment", "پرداخت"
        SHIPPING = "shipping", "ارسال"
        RETURN = "return", "مرجوعی"
        REFUND = "refund", "بازپرداخت"
        ACCOUNT = "account", "حساب کاربری"
        SYSTEM = "system", "سیستم"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )

    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.SYSTEM,
        db_index=True,
    )

    title = models.CharField(max_length=180)
    message = models.TextField()

    # مسیر داخلی مرتبط؛ مانند صفحه جزئیات سفارش
    target_url = models.CharField(max_length=500, blank=True)

    # برای جلوگیری از ساخت اعلان تکراری در رویدادهای قابل تکرار
    idempotency_key = models.CharField(
        max_length=200,
        unique=True,
        null=True,
        blank=True,
    )

    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    email_sent_at = models.DateTimeField(null=True, blank=True)
    email_error = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["user", "is_read", "-created_at"],
                name="notif_user_read_date_idx",
            ),
        ]
        verbose_name = "اعلان"
        verbose_name_plural = "اعلان‌ها"

    def __str__(self):
        return f"{self.user} - {self.title}"