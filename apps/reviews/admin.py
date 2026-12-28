from django.contrib import admin

from .models import ProductReview


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):

    list_display = (
        "product",
        "user",
        "rating",
        "status",
        "is_verified_purchase",
        "created_at",
    )

    list_filter = (
        "status",
        "rating",
        "is_verified_purchase",
        "created_at",
    )

    search_fields = (
        "product__name",
        "user__username",
        "user__email",
        "title",
        "body",
    )

    readonly_fields = (
        "is_verified_purchase",
        "created_at",
        "updated_at",
        "moderated_at",
    )

    list_select_related = (
        "product",
        "user",
    )

    actions = (
        "approve_reviews",
        "reject_reviews",
    )

    @admin.action(description="تأیید دیدگاه‌های انتخاب‌شده")
    def approve_reviews(self, request, queryset):
        for review in queryset:
            review.approve()

    @admin.action(description="رد دیدگاه‌های انتخاب‌شده")
    def reject_reviews(self, request, queryset):
        for review in queryset:
            review.reject()