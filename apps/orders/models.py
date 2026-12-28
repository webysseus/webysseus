import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


def generate_order_number():
    """Generate a readable, unique order reference."""
    date_part = timezone.localdate().strftime("%Y%m%d")
    random_part = uuid.uuid4().hex[:8].upper()
    return f"ORD-{date_part}-{random_part}"


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING_PAYMENT = "pending_payment", "در انتظار پرداخت"
        PAID = "paid", "پرداخت شده"
        PROCESSING = "processing", "در حال آماده‌سازی"
        SHIPPED = "shipped", "ارسال شده"
        DELIVERED = "delivered", "تحویل شده"
        CANCELLED = "cancelled", "لغو شده"
        EXPIRED = "expired", "منقضی شده"

    class ShippingStatus(models.TextChoices):
        UNCONFIRMED = "unconfirmed", "هزینه ارسال تعیین نشده"
        CONFIRMED = "confirmed", "هزینه ارسال تأیید شده"

    order_number = models.CharField(
        max_length=30,
        unique=True,
        default=generate_order_number,
        editable=False,
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="orders",
    )

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.PENDING_PAYMENT,
        db_index=True,
    )

    # Delivery address snapshot.
    recipient_name = models.CharField(max_length=150)
    recipient_phone = models.CharField(max_length=30)
    province = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    address_line = models.TextField()
    alley = models.CharField(max_length=150, blank=True)
    building_number = models.CharField(max_length=30, blank=True)
    unit = models.CharField(max_length=30, blank=True)
    postal_code = models.CharField(max_length=20)
    delivery_notes = models.TextField(blank=True)

    # All monetary amounts are integer Rial.
    subtotal_rial = models.PositiveBigIntegerField(default=0)

    coupon = models.ForeignKey(
        "promotions.Coupon",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
        verbose_name="کد تخفیف",
    )

    coupon_code_snapshot = models.CharField(
        "کد تخفیف ثبت‌شده",
        max_length=40,
        blank=True,
    )

    discount_rial = models.PositiveBigIntegerField(
        "مبلغ تخفیف (ریال)",
        default=0,
    )
    
    shipping_cost_rial = models.PositiveBigIntegerField(default=0)
    total_rial = models.PositiveBigIntegerField(default=0)

    shipping_status = models.CharField(
        max_length=20,
        choices=ShippingStatus.choices,
        default=ShippingStatus.UNCONFIRMED,
    )

    shipping_method_name = models.CharField(
        "روش ارسال",
        max_length=100,
        blank=True,
    )

    shipping_method_code = models.CharField(
        "کد روش ارسال",
        max_length=50,
        blank=True,
    )

    shipping_estimated_min_days = models.PositiveSmallIntegerField(
        "حداقل زمان تحویل (روز)",
        null=True,
        blank=True,
    )

    shipping_estimated_max_days = models.PositiveSmallIntegerField(
        "حداکثر زمان تحویل (روز)",
        null=True,
        blank=True,
    )

    customer_notes = models.TextField(blank=True)
    staff_notes = models.TextField(blank=True)

    expires_at = models.DateTimeField(db_index=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "created_at"]),
            models.Index(fields=["status", "expires_at"]),
        ]
        verbose_name = "سفارش"
        verbose_name_plural = "سفارش‌ها"

    def __str__(self):
        return self.order_number

    @property
    def shipping_cost_is_confirmed(self):
        return self.shipping_status == self.ShippingStatus.CONFIRMED


class OrderItem(models.Model):
    """A permanent snapshot of one product purchased in an order."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
    )

    # Keep snapshots even if the original catalog item is removed.
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )

    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )

    product_name = models.CharField(max_length=250)
    product_sku = models.CharField(max_length=100)
    variant_name = models.CharField(max_length=250, blank=True)
    variant_sku = models.CharField(max_length=100, blank=True)

    unit_price_rial = models.PositiveBigIntegerField()
    quantity = models.PositiveIntegerField()
    line_total_rial = models.PositiveBigIntegerField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1),
                name="order_item_quantity_at_least_one",
            ),
        ]
        verbose_name = "قلم سفارش"
        verbose_name_plural = "اقلام سفارش"

    def __str__(self):
        return f"{self.product_name} × {self.quantity}"