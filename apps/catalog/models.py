from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse


class Category(models.Model):
    
    name = models.CharField(max_length=150)

    slug = models.SlugField(
        max_length=180,
        unique=True,
        help_text="Unique URL identifier, for example: mobile-phones",
    )

    description = models.TextField(blank=True)

    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="children",
    )

    image = models.ImageField(
        upload_to="catalog/categories/",
        blank=True,
    )

    sort_order = models.PositiveIntegerField(default=0)

    is_active = models.BooleanField(default=True)

    # SEO fields.
    seo_title = models.CharField(max_length=180, blank=True)
    seo_description = models.CharField(max_length=320, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "دسته‌بندی"
        verbose_name_plural = "دسته‌بندی‌ها"
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name

    def clean(self):
        """
        Prevent a category from becoming its own ancestor.

        This prevents circular category hierarchies.
        """

        super().clean()

        parent = self.parent

        visited = set()

        if self.pk:
            visited.add(self.pk)

        while parent:
            if parent.pk in visited:
                raise ValidationError({
                    "parent": "ساختار دسته‌بندی نمی‌تواند حلقه ایجاد کند."
                })

            visited.add(parent.pk)
            parent = parent.parent

    def get_absolute_url(self):
        return reverse(
            "catalog:category_detail",
            kwargs={"slug": self.slug},
        )

    def get_ancestors(self):
        """Return parent categories, starting from the immediate parent."""

        ancestors = []
        parent = self.parent

        while parent:
            ancestors.append(parent)
            parent = parent.parent

        return ancestors


class ProductAttribute(models.Model):
    """
    Reusable attribute definition.

    Examples:
        Color -> select
        Weight -> decimal
        RAM -> integer
        Waterproof -> boolean
        Material -> select
    """

    class DataType(models.TextChoices):
        TEXT = "text", "متن"
        INTEGER = "integer", "عدد صحیح"
        DECIMAL = "decimal", "عدد اعشاری"
        BOOLEAN = "boolean", "بله / خیر"
        SELECT = "select", "انتخاب یک گزینه"
        MULTISELECT = "multiselect", "انتخاب چند گزینه"
        COLOR = "color", "رنگ"

    name = models.CharField(max_length=120)

    code = models.SlugField(
        max_length=140,
        unique=True,
        help_text="Unique internal identifier, e.g. ram-size",
    )

    data_type = models.CharField(
        max_length=20,
        choices=DataType.choices,
    )

    # Used for integer and decimal attributes.
    unit = models.CharField(
        max_length=30,
        blank=True,
        help_text="Examples: GB, kg, cm",
    )

    # Used for SELECT and MULTISELECT.
    # Example: ["Black", "White", "Blue"]
    choices = models.JSONField(default=list, blank=True)

    is_filterable = models.BooleanField(default=False)

    # Indicates that this attribute can distinguish product variants.
    # Example: Size and Color.
    is_variant = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "ویژگی محصول"
        verbose_name_plural = "ویژگی‌های محصول"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()

        if self.data_type in {
            self.DataType.SELECT,
            self.DataType.MULTISELECT,
        }:
            if not isinstance(self.choices, list):
                raise ValidationError({
                    "choices": "گزینه‌ها باید به شکل یک فهرست باشند."
                })

            if not self.choices:
                raise ValidationError({
                    "choices": "برای این نوع ویژگی باید گزینه تعریف شود."
                })

            if any(
                not isinstance(item, str) or not item.strip()
                for item in self.choices
            ):
                raise ValidationError({
                    "choices": "تمام گزینه‌ها باید متن غیرخالی باشند."
                })

            normalized = [
                item.strip() for item in self.choices
            ]

            if len(normalized) != len(set(normalized)):
                raise ValidationError({
                    "choices": "گزینه‌های تکراری مجاز نیستند."
                })

            self.choices = normalized

        elif self.choices:
            raise ValidationError({
                "choices": "این نوع ویژگی به فهرست گزینه‌ها نیاز ندارد."
            })

    @property
    def has_choices(self):
        return self.data_type in {
            self.DataType.SELECT,
            self.DataType.MULTISELECT,
        }


class CategoryAttribute(models.Model):
    """
    Connect an attribute to a category.

    A category can use many attributes.
    An attribute can be reused by many categories.

    Child categories can override the configuration of an inherited
    attribute without creating a duplicate attribute definition.
    """

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="attribute_assignments",
    )

    attribute = models.ForeignKey(
        ProductAttribute,
        on_delete=models.PROTECT,
        related_name="category_assignments",
    )

    is_required = models.BooleanField(default=False)

    is_filterable = models.BooleanField(default=False)

    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "ویژگی دسته‌بندی"
        verbose_name_plural = "ویژگی‌های دسته‌بندی"

        ordering = ["sort_order", "id"]

        constraints = [
            models.UniqueConstraint(
                fields=["category", "attribute"],
                name="unique_category_attribute",
            ),
        ]

    def __str__(self):
        return f"{self.category.name} - {self.attribute.name}"




import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils.text import slugify


def generate_sku(prefix):

    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"


class Product(models.Model):

    class ProductType(models.TextChoices):
        PHYSICAL = "physical", "فیزیکی"
        DIGITAL = "digital", "دیجیتال"

    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        PUBLISHED = "published", "منتشر شده"
        ARCHIVED = "archived", "بایگانی شده"

    name = models.CharField(max_length=250, verbose_name="نام محصول")

    slug = models.SlugField(
        max_length=220,
        unique=True,
        verbose_name="آدرس محصول",
    )

    sku = models.CharField(
        max_length=64,
        unique=True,
        blank=True,
        verbose_name="شناسه کالا (SKU)",
    )

    barcode = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
        verbose_name="بارکد",
    )

    product_type = models.CharField(
        max_length=20,
        choices=ProductType.choices,
        default=ProductType.PHYSICAL,
        verbose_name="نوع محصول",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
        verbose_name="وضعیت انتشار",
    )

    # A product can appear in multiple categories.
    categories = models.ManyToManyField(
        Category,
        related_name="products",
        blank=True,
        verbose_name="دسته‌بندی‌ها",
    )

    # The primary category is used for canonical URLs and SEO.
    primary_category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="primary_products",
        null=True,
        blank=True,
        verbose_name="دسته‌بندی اصلی",
    )

    short_description = models.CharField(
        max_length=500,
        blank=True,
        verbose_name="توضیح کوتاه",
    )

    description = models.TextField(
        blank=True,
        verbose_name="توضیحات کامل",
    )

    # All monetary values are stored as integer Rial.
    price_rial = models.PositiveBigIntegerField(
        default=0,
        verbose_name="قیمت (ریال)",
    )

    compare_at_price_rial = models.PositiveBigIntegerField(
        null=True,
        blank=True,
        verbose_name="قیمت قبل از تخفیف (ریال)",
    )

    seo_title = models.CharField(max_length=250, blank=True)
    seo_description = models.CharField(max_length=500, blank=True)

    is_featured = models.BooleanField(
        default=False,
        db_index=True,
        verbose_name="محصول ویژه",
    )

    published_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان انتشار",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "محصول"
        verbose_name_plural = "محصولات"
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["status", "is_featured"]),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # Automatically generate an SKU if one was not supplied.
        if not self.sku:
            self.sku = generate_sku("PRD")

        # Normalize optional barcodes.
        if self.barcode == "":
            self.barcode = None

        super().save(*args, **kwargs)

    def clean(self):
        super().clean()

        if (
            self.compare_at_price_rial is not None
            and self.compare_at_price_rial <= self.price_rial
        ):
            raise ValidationError({
                "compare_at_price_rial": (
                    "قیمت قبل از تخفیف باید بیشتر از قیمت فعلی باشد."
                )
            })

        if (
            self.primary_category_id
            and self.pk
            and not self.categories.filter(
                pk=self.primary_category_id
            ).exists()
        ):
            raise ValidationError({
                "primary_category": (
                    "دسته‌بندی اصلی باید در دسته‌بندی‌های محصول نیز انتخاب شود."
                )
            })

    @property
    def has_discount(self):
        return (
            self.compare_at_price_rial is not None
            and self.compare_at_price_rial > self.price_rial
        )

    @property
    def effective_price_rial(self):
        """
        A simple base price.

        Products with variants may have different variant prices.
        """
        return self.price_rial


class ProductAttributeValue(models.Model):

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="attribute_values",
        null=True,
        blank=True,
    )

    attribute = models.ForeignKey(
        ProductAttribute,
        on_delete=models.PROTECT,
        related_name="product_values",
    )

    text_value = models.CharField(max_length=1000, blank=True)

    integer_value = models.BigIntegerField(null=True, blank=True)

    decimal_value = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        null=True,
        blank=True,
    )

    boolean_value = models.BooleanField(null=True, blank=True)

    json_value = models.JSONField(null=True, blank=True)

    class Meta:
        verbose_name = "مقدار ویژگی محصول"
        verbose_name_plural = "مقادیر ویژگی محصولات"
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(product__isnull=False)
                    | Q(product__isnull=True)
                ),
                name="catalog_attribute_value_target_valid",
            ),
            models.UniqueConstraint(
                fields=["product", "attribute"],
                condition=Q(product__isnull=False),
                name="unique_product_attribute_value",
            ),
        ]

    def __str__(self):
        return f"{self.product} - {self.attribute}"

    def clean(self):
        super().clean()

        if not self.attribute_id:
            return

        data_type = self.attribute.data_type

        fields = {
            "text": self.text_value != "",
            "integer": self.integer_value is not None,
            "decimal": self.decimal_value is not None,
            "boolean": self.boolean_value is not None,
            "json": self.json_value is not None,
        }

        expected = {
            ProductAttribute.DataType.TEXT: "text",
            ProductAttribute.DataType.COLOR: "text",
            ProductAttribute.DataType.SELECT: "text",
            ProductAttribute.DataType.INTEGER: "integer",
            ProductAttribute.DataType.DECIMAL: "decimal",
            ProductAttribute.DataType.BOOLEAN: "boolean",
            ProductAttribute.DataType.MULTISELECT: "json",
        }

        expected_field = expected.get(data_type)

        if expected_field is None:
            raise ValidationError("نوع ویژگی پشتیبانی نمی‌شود.")

        populated = [
            key for key, has_value in fields.items() if has_value
        ]

        if populated != [expected_field]:
            raise ValidationError(
                "فقط فیلد متناسب با نوع ویژگی باید مقدار داشته باشد."
            )

        if data_type == ProductAttribute.DataType.SELECT:
            if self.text_value not in self.attribute.choices:
                raise ValidationError({
                    "text_value": "مقدار انتخاب‌شده معتبر نیست."
                })

        if data_type == ProductAttribute.DataType.MULTISELECT:
            if not isinstance(self.json_value, list):
                raise ValidationError({
                    "json_value": "مقدار چندانتخابی باید یک فهرست باشد."
                })

            if not all(
                isinstance(value, str)
                and value in self.attribute.choices
                for value in self.json_value
            ):
                raise ValidationError({
                    "json_value": "یک یا چند مقدار انتخاب‌شده معتبر نیست."
                })


class ProductVariant(models.Model):

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="variants",
        verbose_name="محصول",
    )

    name = models.CharField(
        max_length=250,
        blank=True,
        verbose_name="نام تنوع",
    )

    sku = models.CharField(
        max_length=64,
        unique=True,
        blank=True,
        verbose_name="شناسه تنوع (SKU)",
    )

    barcode = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
        verbose_name="بارکد",
    )

    option_values = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="مقادیر ویژگی‌های تنوع",
    )

    price_rial = models.PositiveBigIntegerField(
        null=True,
        blank=True,
        verbose_name="قیمت اختصاصی (ریال)",
    )

    compare_at_price_rial = models.PositiveBigIntegerField(
        null=True,
        blank=True,
        verbose_name="قیمت قبل از تخفیف (ریال)",
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name="فعال",
    )

    sort_order = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "تنوع محصول"
        verbose_name_plural = "تنوع‌های محصول"
        indexes = [
            models.Index(fields=["product", "is_active"]),
        ]

    def __str__(self):
        return self.name or f"{self.product.name} - {self.sku}"

    def save(self, *args, **kwargs):
        if not self.sku:
            self.sku = generate_sku("VAR")

        if self.barcode == "":
            self.barcode = None

        super().save(*args, **kwargs)

    def clean(self):
        super().clean()

        if not isinstance(self.option_values, dict):
            raise ValidationError({
                "option_values": "مقادیر تنوع باید یک شیء معتبر باشند."
            })

        if (
            self.compare_at_price_rial is not None
            and self.compare_at_price_rial
            <= (
                self.price_rial
                if self.price_rial is not None
                else self.product.price_rial
            )
        ):
            raise ValidationError({
                "compare_at_price_rial": (
                    "قیمت قبل از تخفیف باید بیشتر از قیمت فعلی باشد."
                )
            })

        if not self.product_id:
            return

        allowed_attributes = {}

        for category in self.product.categories.all():
            for assignment in category.attribute_assignments.select_related(
                "attribute"
            ).filter(attribute__is_active=True):
                if assignment.attribute.is_variant:
                    allowed_attributes[assignment.attribute.code] = (
                        assignment.attribute
                    )

        for code, value in self.option_values.items():
            attribute = allowed_attributes.get(code)

            if attribute is None:
                raise ValidationError({
                    "option_values": (
                        f"ویژگی تنوع «{code}» برای این محصول مجاز نیست."
                    )
                })

            if attribute.data_type == ProductAttribute.DataType.SELECT:
                if value not in attribute.choices:
                    raise ValidationError({
                        "option_values": (
                            f"مقدار ویژگی «{code}» معتبر نیست."
                        )
                    })

            elif attribute.data_type == ProductAttribute.DataType.MULTISELECT:
                if (
                    not isinstance(value, list)
                    or not all(
                        isinstance(item, str)
                        and item in attribute.choices
                        for item in value
                    )
                ):
                    raise ValidationError({
                        "option_values": (
                            f"مقادیر ویژگی «{code}» معتبر نیستند."
                        )
                    })

            elif attribute.data_type in (
                ProductAttribute.DataType.TEXT,
                ProductAttribute.DataType.COLOR,
            ):
                if not isinstance(value, str):
                    raise ValidationError({
                        "option_values": (
                            f"مقدار ویژگی «{code}» باید متن باشد."
                        )
                    })


class ProductImage(models.Model):

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",
        verbose_name="محصول",
    )

    image = models.ImageField(
        upload_to="catalog/products/",
        verbose_name="تصویر",
    )

    alt_text = models.CharField(
        max_length=250,
        blank=True,
        verbose_name="متن جایگزین تصویر",
    )

    is_primary = models.BooleanField(
        default=False,
        verbose_name="تصویر اصلی",
    )

    sort_order = models.PositiveIntegerField(
        default=0,
        verbose_name="ترتیب نمایش",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "تصویر محصول"
        verbose_name_plural = "تصاویر محصول"
        constraints = [
            models.UniqueConstraint(
                fields=["product"],
                condition=Q(is_primary=True),
                name="one_primary_image_per_product",
            )
        ]

    def __str__(self):
        return f"تصویر {self.product.name}"

    def clean(self):
        super().clean()

        if self.is_primary and self.product_id:
            existing = ProductImage.objects.filter(
                product_id=self.product_id,
                is_primary=True,
            ).exclude(pk=self.pk)

            if existing.exists():
                raise ValidationError({
                    "is_primary": "این محصول از قبل تصویر اصلی دارد."
                })
