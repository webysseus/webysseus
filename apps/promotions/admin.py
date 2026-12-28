from django.contrib import admin
from django.utils import timezone

from .models import Coupon


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):

    list_display = (
        "code",
        "discount_type",
        "discount_value",
        "is_active",
        "valid_from",
        "valid_until",
        "maximum_uses",
    )

    list_filter = (
        "is_active",
        "discount_type",
    )

    search_fields = (
        "code",
        "description",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "اطلاعات کد تخفیف",
            {
                "fields": (
                    "code",
                    "description",
                    "is_active",
                )
            },
        ),
        (
            "تنظیمات تخفیف",
            {
                "fields": (
                    "discount_type",
                    "discount_value",
                    "minimum_subtotal_rial",
                    "maximum_discount_rial",
                )
            },
        ),
        (
            "محدودیت استفاده",
            {
                "fields": (
                    "maximum_uses",
                    "maximum_uses_per_customer",
                )
            },
        ),
        (
            "بازه اعتبار",
            {
                "fields": (
                    "valid_from",
                    "valid_until",
                )
            },
        ),
        (
            "اطلاعات سیستمی",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )

    ordering = ("-created_at",)

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-created_at")