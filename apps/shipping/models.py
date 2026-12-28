from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from django.conf import settings
from django.utils import timezone

class ShippingMethod(models.Model):
    class MethodType(models.TextChoices):
        POST = "post", "پست"
        TIPAX = "tipax", "تیپاکس"
        COURIER = "courier", "پیک"
        PICKUP = "pickup", "تحویل حضوری"
        CUSTOM = "custom", "روش اختصاصی"

    name = models.CharField("نام روش ارسال", max_length=100)
    code = models.SlugField("کد یکتا", max_length=50, unique=True)
    method_type = models.CharField(
        "نوع ارسال",
        max_length=20,
        choices=MethodType.choices,
        default=MethodType.CUSTOM,
    )
    description = models.TextField("توضیحات", blank=True)
    is_active = models.BooleanField("فعال", default=True)
    sort_order = models.PositiveSmallIntegerField("ترتیب نمایش", default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name = "روش ارسال"
        verbose_name_plural = "روش‌های ارسال"

    def __str__(self):
        return self.name


class ShippingZone(models.Model):
    name = models.CharField("نام محدوده", max_length=100)
    province = models.CharField("استان", max_length=100)
    city = models.CharField(
        "شهر",
        max_length=100,
        blank=True,
        help_text="خالی باشد یعنی تمام شهرهای این استان.",
    )
    is_active = models.BooleanField("فعال", default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["province", "city"]
        verbose_name = "محدوده ارسال"
        verbose_name_plural = "محدوده‌های ارسال"
        constraints = [
            models.UniqueConstraint(
                fields=["province", "city"],
                name="unique_shipping_province_city",
            )
        ]

    def __str__(self):
        return f"{self.province} - {self.city or 'تمام شهرها'}"


class ShippingRate(models.Model):
    zone = models.ForeignKey(
        ShippingZone,
        on_delete=models.PROTECT,
        related_name="rates",
        verbose_name="محدوده",
    )
    method = models.ForeignKey(
        ShippingMethod,
        on_delete=models.PROTECT,
        related_name="rates",
        verbose_name="روش ارسال",
    )

    base_cost_rial = models.PositiveBigIntegerField(
        "هزینه پایه (ریال)",
        default=0,
    )
    free_shipping_threshold_rial = models.PositiveBigIntegerField(
        "حداقل مبلغ برای ارسال رایگان (ریال)",
        null=True,
        blank=True,
    )
    estimated_min_days = models.PositiveSmallIntegerField(
        "حداقل زمان تحویل (روز)",
        default=1,
    )
    estimated_max_days = models.PositiveSmallIntegerField(
        "حداکثر زمان تحویل (روز)",
        default=3,
    )
    is_active = models.BooleanField("فعال", default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["base_cost_rial"]
        verbose_name = "تعرفه ارسال"
        verbose_name_plural = "تعرفه‌های ارسال"
        constraints = [
            models.UniqueConstraint(
                fields=["zone", "method"],
                name="unique_shipping_rate_zone_method",
            ),
            models.CheckConstraint(
                condition=Q(estimated_max_days__gte=models.F("estimated_min_days")),
                name="shipping_max_days_gte_min_days",
            ),
        ]

    def clean(self):
        super().clean()

        if (
            self.free_shipping_threshold_rial is not None
            and self.free_shipping_threshold_rial < self.base_cost_rial
        ):
            raise ValidationError({
                "free_shipping_threshold_rial":
                    "آستانه ارسال رایگان نباید کمتر از هزینه پایه باشد."
            })

    def __str__(self):
        return f"{self.method.name} - {self.zone}"


class Shipment(models.Model):
    class Status(models.TextChoices):
        PREPARING = "preparing", "در حال آماده‌سازی"
        SHIPPED = "shipped", "تحویل به شرکت حمل"
        IN_TRANSIT = "in_transit", "در مسیر تحویل"
        DELIVERED = "delivered", "تحویل داده شده"
        EXCEPTION = "exception", "دارای مشکل"
        RETURNED = "returned", "مرجوع شده"

    order = models.OneToOneField(
        "orders.Order",
        on_delete=models.PROTECT,
        related_name="shipment",
        verbose_name="سفارش",
    )

    carrier_name = models.CharField(
        "شرکت حمل",
        max_length=100,
        blank=True,
    )
    tracking_code = models.CharField(
        "کد رهگیری",
        max_length=150,
        blank=True,
        db_index=True,
    )
    status = models.CharField(
        "وضعیت مرسوله",
        max_length=20,
        choices=Status.choices,
        default=Status.PREPARING,
    )
    shipped_at = models.DateTimeField(
        "زمان ارسال",
        null=True,
        blank=True,
    )
    delivered_at = models.DateTimeField(
        "زمان تحویل",
        null=True,
        blank=True,
    )
    staff_notes = models.TextField("یادداشت داخلی", blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "مرسوله"
        verbose_name_plural = "مرسوله‌ها"

    def __str__(self):
        return f"مرسوله سفارش {self.order.order_number}"


class ShipmentEvent(models.Model):
    shipment = models.ForeignKey(
        Shipment,
        on_delete=models.CASCADE,
        related_name="events",
        verbose_name="مرسوله",
    )
    status = models.CharField(
        "وضعیت",
        max_length=20,
        choices=Shipment.Status.choices,
    )
    description = models.CharField(
        "شرح رویداد",
        max_length=255,
    )
    location = models.CharField(
        "موقعیت",
        max_length=150,
        blank=True,
    )
    staff_note = models.TextField("یادداشت داخلی", blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="ثبت‌کننده",
    )
    created_at = models.DateTimeField(
        "زمان رویداد",
        default=timezone.now,
        db_index=True,
    )

    class Meta:
        ordering = ["created_at", "pk"]
        verbose_name = "رویداد رهگیری"
        verbose_name_plural = "رویدادهای رهگیری"

    def __str__(self):
        return f"{self.shipment} — {self.get_status_display()}"