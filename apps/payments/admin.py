from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "order",
        "provider",
        "amount_rial",
        "status",
        "reference_id",
        "created_at",
    )

    list_filter = (
        "provider",
        "status",
        "created_at",
    )

    search_fields = (
        "order__order_number",
        "authority",
        "reference_id",
    )

    readonly_fields = (
        "order",
        "provider",
        "status",
        "amount_rial",
        "authority",
        "reference_id",
        "card_pan",
        "failure_code",
        "failure_message",
        "gateway_response",
        "verified_at",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False