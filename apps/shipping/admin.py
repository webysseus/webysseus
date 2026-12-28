from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from apps.shipping.models import (
    Shipment,
    ShipmentEvent,
    ShippingMethod,
    ShippingRate,
    ShippingZone,
)
from apps.shipping.fulfillment import (
    dispatch_shipment,
    update_shipment_status,
)


@admin.register(ShippingMethod)
class ShippingMethodAdmin(admin.ModelAdmin):
    list_display = ("name", "method_type", "code", "is_active", "sort_order")
    list_filter = ("method_type", "is_active")
    search_fields = ("name", "code")
    prepopulated_fields = {"code": ("name",)}


@admin.register(ShippingZone)
class ShippingZoneAdmin(admin.ModelAdmin):
    list_display = ("name", "province", "city", "is_active")
    list_filter = ("province", "is_active")
    search_fields = ("name", "province", "city")


@admin.register(ShippingRate)
class ShippingRateAdmin(admin.ModelAdmin):
    list_display = (
        "zone",
        "method",
        "base_cost_rial",
        "free_shipping_threshold_rial",
        "estimated_min_days",
        "estimated_max_days",
        "is_active",
    )
    list_filter = ("method", "zone", "is_active")
    search_fields = ("zone__name", "zone__province", "method__name")


class ShipmentEventInline(admin.TabularInline):
    model = ShipmentEvent
    extra = 0
    can_delete = False
    fields = (
        "status",
        "description",
        "location",
        "created_by",
        "created_at",
    )
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = (
        "order",
        "carrier_name",
        "tracking_code",
        "status",
        "shipped_at",
        "delivered_at",
    )
    list_filter = ("status", "carrier_name")
    search_fields = (
        "order__order_number",
        "tracking_code",
        "carrier_name",
        "order__recipient_name",
        "order__recipient_phone",
    )
    readonly_fields = (
        "shipped_at",
        "delivered_at",
        "created_at",
        "updated_at",
    )
    inlines = [ShipmentEventInline]

    actions = [
        "dispatch_selected",
        "mark_selected_in_transit",
        "mark_selected_delivered",
    ]

    @admin.action(description="تحویل به شرکت حمل و ارسال مرسوله")
    def dispatch_selected(self, request, queryset):
        succeeded = 0

        for shipment in queryset:
            try:
                dispatch_shipment(
                    shipment,
                    user=request.user,
                )
                succeeded += 1
            except ValidationError as exc:
                self.message_user(
                    request,
                    f"{shipment}: {exc}",
                    level=messages.ERROR,
                )

        if succeeded:
            self.message_user(
                request,
                f"{succeeded} مرسوله ارسال شد.",
                level=messages.SUCCESS,
            )

    @admin.action(description="ثبت وضعیت در مسیر تحویل")
    def mark_selected_in_transit(self, request, queryset):
        self._update_selected(
            request,
            queryset,
            Shipment.Status.IN_TRANSIT,
            "مرسوله در مسیر تحویل قرار گرفت.",
        )

    @admin.action(description="ثبت تحویل مرسوله")
    def mark_selected_delivered(self, request, queryset):
        self._update_selected(
            request,
            queryset,
            Shipment.Status.DELIVERED,
            "مرسوله به مشتری تحویل داده شد.",
        )

    def _update_selected(self, request, queryset, status, description):
        succeeded = 0

        for shipment in queryset:
            try:
                update_shipment_status(
                    shipment=shipment,
                    new_status=status,
                    description=description,
                    user=request.user,
                )
                succeeded += 1
            except ValidationError as exc:
                self.message_user(
                    request,
                    f"{shipment}: {exc}",
                    level=messages.ERROR,
                )

        if succeeded:
            self.message_user(
                request,
                f"وضعیت {succeeded} مرسوله به‌روزرسانی شد.",
                level=messages.SUCCESS,
            )