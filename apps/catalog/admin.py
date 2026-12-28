from django.contrib import admin

from apps.catalog.models import (
    Category,
    CategoryAttribute,
    ProductAttribute,
)


class CategoryAttributeInline(admin.TabularInline):
    model = CategoryAttribute

    extra = 1

    autocomplete_fields = ["attribute"]

    fields = [
        "attribute",
        "is_required",
        "is_filterable",
        "sort_order",
    ]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "parent",
        "slug",
        "sort_order",
        "is_active",
    ]

    list_filter = [
        "is_active",
        "parent",
    ]

    search_fields = [
        "name",
        "slug",
    ]

    prepopulated_fields = {
        "slug": ("name",),
    }

    autocomplete_fields = ["parent"]

    inlines = [CategoryAttributeInline]

    fieldsets = [
        (
            "اطلاعات دسته‌بندی",
            {
                "fields": [
                    "name",
                    "slug",
                    "parent",
                    "description",
                    "image",
                    "sort_order",
                    "is_active",
                ]
            },
        ),
        (
            "بهینه‌سازی موتور جستجو",
            {
                "fields": [
                    "seo_title",
                    "seo_description",
                ],
                "classes": ["collapse"],
            },
        ),
    ]


@admin.register(ProductAttribute)
class ProductAttributeAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "code",
        "data_type",
        "unit",
        "is_filterable",
        "is_variant",
        "is_active",
    ]

    list_filter = [
        "data_type",
        "is_filterable",
        "is_variant",
        "is_active",
    ]

    search_fields = [
        "name",
        "code",
    ]

    prepopulated_fields = {
        "code": ("name",),
    }


@admin.register(CategoryAttribute)
class CategoryAttributeAdmin(admin.ModelAdmin):
    list_display = [
        "category",
        "attribute",
        "is_required",
        "is_filterable",
        "sort_order",
    ]

    list_filter = [
        "category",
        "is_required",
        "is_filterable",
    ]

    search_fields = [
        "category__name",
        "attribute__name",
        "attribute__code",
    ]

    autocomplete_fields = [
        "category",
        "attribute",
    ]


from .forms import ProductForm
from .models import (
    Product,
    ProductAttributeValue,
    ProductImage,
    ProductVariant,
)


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = [
        "image",
        "alt_text",
        "is_primary",
        "sort_order",
    ]


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 0
    fields = [
        "name",
        "sku",
        "barcode",
        "option_values",
        "price_rial",
        "compare_at_price_rial",
        "is_active",
        "sort_order",
    ]
    readonly_fields = ["sku"]


class ProductAttributeValueInline(admin.TabularInline):
    model = ProductAttributeValue
    extra = 0
    autocomplete_fields = ["attribute"]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form = ProductForm

    list_display = [
        "name",
        "sku",
        "product_type",
        "price_rial",
        "status",
        "is_featured",
        "created_at",
    ]

    list_filter = [
        "product_type",
        "status",
        "is_featured",
        "created_at",
    ]

    search_fields = [
        "name",
        "sku",
        "barcode",
        "description",
    ]

    prepopulated_fields = {
        "slug": ("name",),
    }

    autocomplete_fields = [
        "categories",
        "primary_category",
    ]

    readonly_fields = [
        "created_at",
        "updated_at",
    ]

    inlines = [
        ProductVariantInline,
        ProductImageInline,
        ProductAttributeValueInline,
    ]

    fieldsets = [
        (
            "اطلاعات اصلی",
            {
                "fields": (
                    "name",
                    "slug",
                    "sku",
                    "barcode",
                    "product_type",
                    "status",
                )
            },
        ),
        (
            "دسته‌بندی",
            {
                "fields": (
                    "categories",
                    "primary_category",
                )
            },
        ),
        (
            "توضیحات",
            {
                "fields": (
                    "short_description",
                    "description",
                )
            },
        ),
        (
            "قیمت‌گذاری",
            {
                "fields": (
                    "price_rial",
                    "compare_at_price_rial",
                )
            },
        ),
        (
            "تنظیمات فروشگاه",
            {
                "fields": (
                    "is_featured",
                    "published_at",
                )
            },
        ),
        (
            "سئو",
            {
                "fields": (
                    "seo_title",
                    "seo_description",
                )
            },
        ),
        (
            "اطلاعات سیستمی",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                ),
                "classes": ("collapse",),
            },
        ),
    ]


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "product",
        "sku",
        "price_rial",
        "is_active",
    ]

    list_filter = ["is_active"]
    search_fields = ["name", "sku", "barcode", "product__name"]
    autocomplete_fields = ["product"]


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = [
        "product",
        "alt_text",
        "is_primary",
        "sort_order",
    ]

    list_filter = ["is_primary"]
    search_fields = ["product__name", "alt_text"]
    autocomplete_fields = ["product"]


@admin.register(ProductAttributeValue)
class ProductAttributeValueAdmin(admin.ModelAdmin):
    list_display = [
        "product",
        "attribute",
        "text_value",
        "integer_value",
        "decimal_value",
        "boolean_value",
    ]

    search_fields = [
        "product__name",
        "attribute__name",
    ]

    autocomplete_fields = [
        "product",
        "attribute",
    ]
