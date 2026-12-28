from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "user",
        "category",
        "is_read",
        "email_sent_at",
        "created_at",
    )

    list_filter = (
        "category",
        "is_read",
        "created_at",
    )

    search_fields = (
        "title",
        "message",
        "user__email",
        "user__phone_number",
    )

    readonly_fields = (
        "created_at",
        "read_at",
        "email_sent_at",
        "email_error",
    )

    ordering = ("-created_at",)