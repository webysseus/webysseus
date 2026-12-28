from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = (
        "product",
        "variant",
        "product_name",
        "product_sku",
        "variant_name",
        "variant_sku",
        "unit_price_rial",
        "quantity",
        "line_total_rial",
    )


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "user",
        "status",
        "total_rial",
        "shipping_status",
        "created_at",
    )

    list_filter = (
        "status",
        "shipping_status",
        "created_at",
    )

    search_fields = (
        "order_number",
        "user__email",
        "user__phone_number",
        "recipient_name",
        "recipient_phone",
    )

    readonly_fields = (
        "order_number",
        "user",
        "subtotal_rial",
        "total_rial",
        "created_at",
        "updated_at",
    )

    inlines = [OrderItemInline]

    fieldsets = (
        (
            "اطلاعات سفارش",
            {
                "fields": (
                    "order_number",
                    "user",
                    "status",
                    "created_at",
                    "updated_at",
                    "expires_at",
                )
            },
        ),
        (
            "گیرنده و نشانی",
            {
                "fields": (
                    "recipient_name",
                    "recipient_phone",
                    "province",
                    "city",
                    "address_line",
                    "alley",
                    "building_number",
                    "unit",
                    "postal_code",
                    "delivery_notes",
                )
            },
        ),
        (
            "مبالغ",
            {
                "fields": (
                    "subtotal_rial",
                    "shipping_cost_rial",
                    "shipping_status",
                    "total_rial",
                )
            },
        ),
        (
            "یادداشت‌ها",
            {
                "fields": (
                    "customer_notes",
                    "staff_notes",
                )
            },
        ),
    )


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = (
        "order",
        "product_name",
        "quantity",
        "unit_price_rial",
        "line_total_rial",
    )

    search_fields = (
        "order__order_number",
        "product_name",
        "product_sku",
    )

    readonly_fields = (
        "order",
        "product",
        "variant",
        "product_name",
        "product_sku",
        "variant_name",
        "variant_sku",
        "unit_price_rial",
        "quantity",
        "line_total_rial",
    )