
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q

from apps.catalog.models import Product, ProductVariant


class Warehouse(models.Model):
    """A physical location where the store holds inventory."""

    name = models.CharField(max_length=150, verbose_name="نام انبار")
    code = models.SlugField(max_length=50, unique=True, verbose_name="کد انبار")
    address = models.TextField(blank=True, verbose_name="نشانی")
    contact_name = models.CharField(max_length=150, blank=True)
    contact_phone = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "انبار"
        verbose_name_plural = "انبارها"

    def __str__(self):
        return f"{self.name} ({self.code})"


class Supplier(models.Model):
    """A supplier that provides products to the store."""

    name = models.CharField(max_length=200, verbose_name="نام تأمین‌کننده")
    code = models.SlugField(max_length=60, unique=True)
    contact_name = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "تأمین‌کننده"
        verbose_name_plural = "تأمین‌کنندگان"

    def __str__(self):
        return self.name


class SupplierProduct(models.Model):
    """Connects a supplier to a product and its purchase cost."""

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name="supplied_products",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="supplier_products",
    )
    supplier_sku = models.CharField(max_length=100, blank=True)
    purchase_price_rial = models.PositiveBigIntegerField(default=0)
    lead_time_days = models.PositiveSmallIntegerField(default=0)
    is_preferred = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["supplier", "product"],
                name="unique_supplier_product",
            )
        ]
        verbose_name = "محصول تأمین‌کننده"
        verbose_name_plural = "محصولات تأمین‌کنندگان"

    def __str__(self):
        return f"{self.supplier.name} - {self.product.name}"


class StockLevel(models.Model):
    """
    Current stock for one product or one variant in one warehouse.

    A row represents the current stock state.
    StockMovement represents the history of changes.
    """

    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="stock_levels",
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="stock_levels",
        null=True,
        blank=True,
    )

    variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.PROTECT,
        related_name="stock_levels",
        null=True,
        blank=True,
    )

    on_hand = models.PositiveIntegerField(default=0)
    reserved_quantity = models.PositiveIntegerField(default=0)

    low_stock_threshold = models.PositiveIntegerField(default=5)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(product__isnull=False, variant__isnull=True)
                    | Q(product__isnull=True, variant__isnull=False)
                ),
                name="stock_level_exactly_one_target",
            ),
            models.CheckConstraint(
                condition=Q(reserved_quantity__lte=F("on_hand")),
                name="stock_reserved_not_above_on_hand",
            ),
            models.UniqueConstraint(
                fields=["warehouse", "product"],
                condition=Q(product__isnull=False),
                name="unique_warehouse_product_stock",
            ),
            models.UniqueConstraint(
                fields=["warehouse", "variant"],
                condition=Q(variant__isnull=False),
                name="unique_warehouse_variant_stock",
            ),
        ]
        indexes = [
            models.Index(fields=["warehouse", "on_hand"]),
        ]
        verbose_name = "موجودی انبار"
        verbose_name_plural = "موجودی انبارها"

    def clean(self):
        super().clean()

        if bool(self.product_id) == bool(self.variant_id):
            raise ValidationError(
                "باید دقیقاً یک محصول یا یک تنوع محصول انتخاب شود."
            )

        if self.variant_id and self.product_id:
            if self.variant.product_id != self.product_id:
                raise ValidationError(
                    "تنوع انتخاب‌شده متعلق به این محصول نیست."
                )

        if self.variant_id and self.variant.product_id:
            if self.product_id:
                raise ValidationError(
                    "برای تنوع، محصول جداگانه انتخاب نکنید."
                )

    @property
    def available_quantity(self):
        return self.on_hand - self.reserved_quantity

    @property
    def is_low_stock(self):
        return self.available_quantity <= self.low_stock_threshold

    @property
    def tracked_product(self):
        if self.variant_id:
            return self.variant.product
        return self.product

    def __str__(self):
        target = self.variant or self.product
        return f"{target} — {self.warehouse.name}"


class StockMovement(models.Model):
    """An auditable record of inventory changes."""

    class MovementType(models.TextChoices):
        OPENING = "opening", "موجودی اولیه"
        RECEIPT = "receipt", "ورود کالا"
        SALE = "sale", "فروش"
        ADJUSTMENT = "adjustment", "اصلاح موجودی"
        RESERVATION = "reservation", "رزرو"
        RELEASE = "release", "آزادسازی رزرو"
        TRANSFER_OUT = "transfer_out", "خروج انتقالی"
        TRANSFER_IN = "transfer_in", "ورود انتقالی"

    stock_level = models.ForeignKey(
        StockLevel,
        on_delete=models.PROTECT,
        related_name="movements",
    )

    movement_type = models.CharField(
        max_length=20,
        choices=MovementType.choices,
    )

    # Signed changes. For example, -3 means three units removed.
    quantity_delta = models.IntegerField(default=0)
    reserved_delta = models.IntegerField(default=0)

    reference = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inventory_movements",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["movement_type", "created_at"]),
        ]
        verbose_name = "گردش موجودی"
        verbose_name_plural = "گردش موجودی"

    def __str__(self):
        return (
            f"{self.get_movement_type_display()} — "
            f"{self.stock_level}"
        )


class StockReservation(models.Model):
    """Quantity temporarily reserved for an order or another workflow."""

    class Status(models.TextChoices):
        ACTIVE = "active", "فعال"
        RELEASED = "released", "آزاد شده"
        CONSUMED = "consumed", "مصرف شده"

    stock_level = models.ForeignKey(
        StockLevel,
        on_delete=models.PROTECT,
        related_name="reservations",
    )

    reference = models.CharField(
        max_length=120,
        help_text="شناسه سفارش یا مرجع رزرو",
    )

    quantity = models.PositiveIntegerField()

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )

    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "expires_at"]),
            models.Index(fields=["reference", "status"]),
        ]
        verbose_name = "رزرو موجودی"
        verbose_name_plural = "رزروهای موجودی"

    def clean(self):
        super().clean()

        if self.quantity <= 0:
            raise ValidationError({
                "quantity": "مقدار رزرو باید بیشتر از صفر باشد."
            })

    def __str__(self):
        return f"{self.reference} — {self.quantity}"


class StockTransfer(models.Model):
    """A transfer between two warehouses."""

    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        IN_TRANSIT = "in_transit", "در حال انتقال"
        RECEIVED = "received", "دریافت شده"
        CANCELLED = "cancelled", "لغو شده"

    reference = models.CharField(max_length=100, unique=True)

    source_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="outgoing_transfers",
    )

    destination_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="incoming_transfers",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )

    notes = models.TextField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "انتقال انبار"
        verbose_name_plural = "انتقالات انبار"

    def clean(self):
        super().clean()

        if (
            self.source_warehouse_id
            and self.destination_warehouse_id
            and self.source_warehouse_id == self.destination_warehouse_id
        ):
            raise ValidationError(
                "انبار مبدأ و مقصد باید متفاوت باشند."
            )

    def __str__(self):
        return self.reference


class StockTransferLine(models.Model):
    """One product or variant included in a warehouse transfer."""

    transfer = models.ForeignKey(
        StockTransfer,
        on_delete=models.CASCADE,
        related_name="lines",
    )

    source_stock = models.ForeignKey(
        StockLevel,
        on_delete=models.PROTECT,
        related_name="transfer_lines_out",
    )

    destination_stock = models.ForeignKey(
        StockLevel,
        on_delete=models.PROTECT,
        related_name="transfer_lines_in",
    )

    quantity = models.PositiveIntegerField()

    class Meta:
        verbose_name = "قلم انتقال"
        verbose_name_plural = "اقلام انتقال"

    def clean(self):
        super().clean()

        if self.quantity is None:
            return

        if self.quantity <= 0:
            raise ValidationError({
                "quantity": "تعداد انتقال باید بیشتر از صفر باشد."
            })

        if not self.transfer_id:
            return

        if (
            self.source_stock_id
            and self.source_stock.warehouse_id
            != self.transfer.source_warehouse_id
        ):
            raise ValidationError("انبار موجودی مبدأ با انتقال هماهنگ نیست.")

        if (
            self.destination_stock_id
            and self.destination_stock.warehouse_id
            != self.transfer.destination_warehouse_id
        ):
            raise ValidationError("انبار موجودی مقصد با انتقال هماهنگ نیست.")

        if self.source_stock_id and self.destination_stock_id:
            source_target = (
                ("variant", self.source_stock.variant_id)
                if self.source_stock.variant_id
                else ("product", self.source_stock.product_id)
            )

            destination_target = (
                ("variant", self.destination_stock.variant_id)
                if self.destination_stock.variant_id
                else ("product", self.destination_stock.product_id)
            )

            if source_target != destination_target:
                raise ValidationError(
                "محصول مبدأ و مقصد باید یکسان باشند."
            )

    def __str__(self):
        return f"{self.transfer.reference} — {self.quantity}"
