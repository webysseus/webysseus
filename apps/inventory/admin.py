
from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from .models import (
    StockLevel,
    StockMovement,
    StockReservation,
    StockTransfer,
    StockTransferLine,
    Supplier,
    SupplierProduct,
    Warehouse,
)
from .services import (
    adjust_stock,
    dispatch_transfer,
    receive_transfer,
)
from django import forms
from django.contrib.admin.helpers import ActionForm
from django.db import transaction



@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "code",
        "contact_name",
        "contact_phone",
        "is_active",
    ]
    list_filter = ["is_active"]
    search_fields = ["name", "code", "address"]


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "phone", "email", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["name", "code", "phone", "email"]


@admin.register(SupplierProduct)
class SupplierProductAdmin(admin.ModelAdmin):
    list_display = [
        "supplier",
        "product",
        "supplier_sku",
        "purchase_price_rial",
        "lead_time_days",
        "is_preferred",
    ]
    list_filter = ["is_preferred", "supplier"]
    search_fields = [
        "supplier__name",
        "product__name",
        "supplier_sku",
    ]
    autocomplete_fields = ["supplier", "product"]


class StockAdjustmentActionForm(ActionForm):
    delta = forms.IntegerField(
        label="تغییر تعداد موجودی",
        help_text=(
            "عدد مثبت برای افزایش و عدد منفی برای کاهش موجودی. "
            "مثلاً 10 یا -5"
        ),
        required=True,
    )

    notes = forms.CharField(
        label="دلیل اصلاح موجودی",
        max_length=500,
        required=True,
        widget=forms.TextInput(
            attrs={
                "placeholder": "مثلاً شمارش فیزیکی انبار",
            }
        ),
    )

    reference = forms.CharField(
        label="شماره مرجع",
        max_length=100,
        required=False,
    )

@admin.register(StockLevel)
class StockLevelAdmin(admin.ModelAdmin):
    action_form = StockAdjustmentActionForm

    list_display = [
        "tracked_product",
        "warehouse",
        "on_hand",
        "reserved_quantity",
        "available_quantity",
        "low_stock_threshold",
        "is_low_stock",
    ]

    list_filter = ["warehouse"]

    search_fields = [
        "product__name",
        "product__sku",
        "variant__name",
        "variant__sku",
        "warehouse__name",
    ]

    autocomplete_fields = [
        "warehouse",
        "product",
        "variant",
    ]

    readonly_fields = [
        "on_hand",
        "reserved_quantity",
        "updated_at",
    ]

    actions = ["adjust_selected_stock"]

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("product", "variant", "warehouse")
        )

    @admin.action(
        description="اصلاح موجودی انبار انتخاب‌شده"
    )
    def adjust_selected_stock(self, request, queryset):
        form = self.action_form(request.POST)
        form.fields["action"].choices = self.get_action_choices(request)
        
        if not form.is_valid():
            self.message_user(
                request,
                f"خطای فرم اصلاح موجودی: {form.errors.as_text()}",
                level=messages.ERROR,
            )
            return

        if queryset.count() != 1:
            self.message_user(
                request,
                "برای اصلاح موجودی، دقیقاً یک ردیف را انتخاب کنید.",
                level=messages.ERROR,
            )
            return

        delta = form.cleaned_data["delta"]
        notes = form.cleaned_data["notes"]
        reference = form.cleaned_data["reference"]

        try:
            with transaction.atomic():
                stock_level = queryset.get()

                adjust_stock(
                    stock_level=stock_level,
                    delta=delta,
                    notes=notes,
                    reference=reference,
                    user=request.user,
                )

        except ValidationError as exc:
            self.message_user(
                request,
                str(exc),
                level=messages.ERROR,
            )
            return

        stock_level.refresh_from_db()

        self.message_user(
            request,
            (
                f"موجودی با موفقیت اصلاح شد. "
                f"موجودی فعلی: {stock_level.on_hand}"
            ),
            level=messages.SUCCESS,
        )
@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = [
        "stock_level",
        "movement_type",
        "quantity_delta",
        "reserved_delta",
        "reference",
        "created_by",
        "created_at",
    ]
    list_filter = ["movement_type", "created_at"]
    search_fields = [
        "reference",
        "stock_level__product__name",
        "stock_level__variant__name",
    ]
    readonly_fields = [
        "stock_level",
        "movement_type",
        "quantity_delta",
        "reserved_delta",
        "reference",
        "notes",
        "created_by",
        "created_at",
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(StockReservation)
class StockReservationAdmin(admin.ModelAdmin):
    list_display = [
        "reference",
        "stock_level",
        "quantity",
        "status",
        "expires_at",
        "created_at",
    ]
    list_filter = ["status", "created_at"]
    search_fields = ["reference"]
    readonly_fields = [
        "stock_level",
        "reference",
        "quantity",
        "status",
        "expires_at",
        "created_at",
        "updated_at",
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class StockTransferLineInline(admin.TabularInline):
    model = StockTransferLine
    extra = 1
    autocomplete_fields = ["source_stock", "destination_stock"]


@admin.register(StockTransfer)
class StockTransferAdmin(admin.ModelAdmin):
    list_display = [
        "reference",
        "source_warehouse",
        "destination_warehouse",
        "status",
        "created_at",
    ]
    list_filter = ["status", "source_warehouse", "destination_warehouse"]
    search_fields = ["reference"]
    autocomplete_fields = [
        "source_warehouse",
        "destination_warehouse",
    ]
    readonly_fields = ["created_at", "updated_at"]
    inlines = [StockTransferLineInline]
    actions = ["dispatch_selected_transfers", "receive_selected_transfers"]

    @admin.action(description="ارسال انتقال‌های انتخاب‌شده")
    def dispatch_selected_transfers(self, request, queryset):
        successful = 0

        for transfer in queryset:
            try:
                dispatch_transfer(transfer=transfer)
                successful += 1
            except ValidationError as exc:
                self.message_user(
                    request,
                    f"{transfer.reference}: {exc}",
                    level=messages.ERROR,
                )

        if successful:
            self.message_user(
                request,
                f"{successful} انتقال با موفقیت ارسال شد.",
                level=messages.SUCCESS,
            )

    @admin.action(description="دریافت انتقال‌های انتخاب‌شده")
    def receive_selected_transfers(self, request, queryset):
        successful = 0

        for transfer in queryset:
            try:
                receive_transfer(transfer=transfer)
                successful += 1
            except ValidationError as exc:
                self.message_user(
                    request,
                    f"{transfer.reference}: {exc}",
                    level=messages.ERROR,
                )

        if successful:
            self.message_user(
                request,
                f"{successful} انتقال با موفقیت دریافت شد.",
                level=messages.SUCCESS,
            )
