import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class ReturnRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی"
        APPROVED = "approved", "تأیید شده"
        REJECTED = "rejected", "رد شده"
        RECEIVED = "received", "کالای مرجوعی دریافت شده"
        REFUNDED = "refunded", "بازپرداخت انجام شده"
        CANCELLED = "cancelled", "لغو شده"

    class RequestType(models.TextChoices):
        RETURN = "return", "مرجوعی کالا"
        REFUND = "refund", "درخواست بازپرداخت"

    request_number = models.CharField(
        max_length=40,
        unique=True,
        editable=False,
    )

    order = models.ForeignKey(
        "orders.Order",
        on_delete=models.PROTECT,
        related_name="return_requests",
    )

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="return_requests",
    )

    request_type = models.CharField(
        max_length=20,
        choices=RequestType.choices,
        default=RequestType.RETURN,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )

    reason = models.TextField()
    customer_notes = models.TextField(blank=True)
    staff_notes = models.TextField(blank=True)

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_return_requests",
    )

    reviewed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["customer", "status"]),
            models.Index(fields=["order", "status"]),
        ]

    def save(self, *args, **kwargs):
        if not self.request_number:
            self.request_number = (
                f"RET-{timezone.now():%Y%m%d}-{uuid.uuid4().hex[:8].upper()}"
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return self.request_number


class ReturnItem(models.Model):
    return_request = models.ForeignKey(
        ReturnRequest,
        on_delete=models.CASCADE,
        related_name="items",
    )

    order_item = models.ForeignKey(
        "orders.OrderItem",
        on_delete=models.PROTECT,
        related_name="return_items",
    )

    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
    )

    unit_price_rial = models.PositiveBigIntegerField()
    line_total_rial = models.PositiveBigIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["return_request", "order_item"],
                name="unique_return_item_per_request",
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1),
                name="return_item_quantity_positive",
            ),
        ]

    def __str__(self):
        return f"{self.order_item.product_name} × {self.quantity}"


class Refund(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار پرداخت"
        COMPLETED = "completed", "بازپرداخت انجام شده"
        FAILED = "failed", "ناموفق"
        CANCELLED = "cancelled", "لغو شده"

    class Method(models.TextChoices):
        ORIGINAL_GATEWAY = "original_gateway", "درگاه پرداخت اصلی"
        BANK_TRANSFER = "bank_transfer", "واریز بانکی"
        MANUAL = "manual", "روش دستی"

    return_request = models.OneToOneField(
        ReturnRequest,
        on_delete=models.PROTECT,
        related_name="refund",
    )

    amount_rial = models.PositiveBigIntegerField(
        validators=[MinValueValidator(1)],
    )

    method = models.CharField(
        max_length=30,
        choices=Method.choices,
        default=Method.ORIGINAL_GATEWAY,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )

    reference_number = models.CharField(max_length=150, blank=True)
    staff_notes = models.TextField(blank=True)

    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Refund for {self.return_request.request_number}"