from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from .models import Refund, ReturnItem, ReturnRequest
from .services import (
    complete_refund,
    create_refund,
    mark_return_received,
    review_return_request,
)


class ReturnItemInline(admin.TabularInline):
    model = ReturnItem
    extra = 0
    readonly_fields = (
        "order_item",
        "quantity",
        "unit_price_rial",
        "line_total_rial",
    )
    can_delete = False
    max_num = 0


@admin.register(ReturnRequest)
class ReturnRequestAdmin(admin.ModelAdmin):
    list_display = (
        "request_number",
        "order",
        "customer",
        "request_type",
        "status",
        "created_at",
    )

    list_filter = ("status", "request_type", "created_at")
    search_fields = (
        "request_number",
        "order__order_number",
        "customer__email",
        "customer__phone_number",
    )

    readonly_fields = (
        "request_number",
        "order",
        "customer",
        "request_type",
        "reason",
        "customer_notes",
        "reviewed_by",
        "reviewed_at",
        "created_at",
        "updated_at",
    )

    fields = (
        "request_number",
        "order",
        "customer",
        "request_type",
        "status",
        "reason",
        "customer_notes",
        "staff_notes",
        "reviewed_by",
        "reviewed_at",
        "created_at",
        "updated_at",
    )

    inlines = [ReturnItemInline]
    actions = [
        "approve_requests",
        "reject_requests",
        "mark_received",
    ]

    @admin.action(description="تأیید درخواست‌های انتخاب‌شده")
    def approve_requests(self, request, queryset):
        self._review(request, queryset, "approved")

    @admin.action(description="رد درخواست‌های انتخاب‌شده")
    def reject_requests(self, request, queryset):
        self._review(request, queryset, "rejected")

    def _review(self, request, queryset, decision):
        success_count = 0

        for return_request in queryset:
            try:
                review_return_request(
                    return_request=return_request,
                    decision=decision,
                    staff_user=request.user,
                    staff_notes=return_request.staff_notes,
                )
                success_count += 1
            except ValidationError as exc:
                self.message_user(
                    request,
                    f"{return_request.request_number}: {exc}",
                    level=messages.ERROR,
                )

        if success_count:
            self.message_user(
                request,
                f"{success_count} درخواست با موفقیت بررسی شد.",
                level=messages.SUCCESS,
            )

    @admin.action(description="ثبت دریافت کالای مرجوعی")
    def mark_received(self, request, queryset):
        success_count = 0

        for return_request in queryset:
            try:
                mark_return_received(
                    return_request=return_request,
                    staff_user=request.user,
                )
                success_count += 1
            except ValidationError as exc:
                self.message_user(
                    request,
                    f"{return_request.request_number}: {exc}",
                    level=messages.ERROR,
                )

        if success_count:
            self.message_user(
                request,
                f"{success_count} درخواست به‌عنوان دریافت‌شده ثبت شد.",
                level=messages.SUCCESS,
            )


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "return_request",
        "amount_rial",
        "method",
        "status",
        "created_at",
        "completed_at",
    )

    list_filter = ("status", "method", "created_at")
    search_fields = (
        "return_request__request_number",
        "return_request__order__order_number",
        "reference_number",
    )

    readonly_fields = (
        "return_request",
        "amount_rial",
        "method",
        "created_at",
        "updated_at",
        "completed_at",
        "processed_by",
    )

    actions = ["mark_completed"]

    @admin.action(description="ثبت تکمیل بازپرداخت")
    def mark_completed(self, request, queryset):
        success_count = 0

        for refund in queryset:
            try:
                complete_refund(
                    refund=refund,
                    staff_user=request.user,
                    reference_number=refund.reference_number,
                )
                success_count += 1
            except ValidationError as exc:
                self.message_user(
                    request,
                    f"بازپرداخت {refund.pk}: {exc}",
                    level=messages.ERROR,
                )

        if success_count:
            self.message_user(
                request,
                f"{success_count} بازپرداخت تکمیل شد.",
                level=messages.SUCCESS,
            )