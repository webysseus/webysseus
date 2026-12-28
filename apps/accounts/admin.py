from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from apps.accounts.models import CustomerAddress

from .models import User


@admin.register(User)
class WebysseusUserAdmin(UserAdmin):

    list_display = (
        "username",
        "display_name",
        "email",
        "phone_number",
        "is_staff",
        "is_active",
    )

    list_filter = (
        "is_staff",
        "is_superuser",
        "is_active",
        "date_joined",
    )

    search_fields = (
        "username",
        "display_name",
        "email",
        "phone_number",
        "first_name",
        "last_name",
    )

    ordering = ("-date_joined",)

    fieldsets = (
        (
            "Account credentials",
            {
                "fields": (
                    "username",
                    "password",
                ),
            },
        ),
        (
            "Personal information",
            {
                "fields": (
                    "display_name",
                    "first_name",
                    "last_name",
                    "email",
                    "phone_number",
                ),
            },
        ),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        (
            "Important dates",
            {
                "fields": (
                    "last_login",
                    "date_joined",
                ),
            },
        ),
    )

    add_fieldsets = (
        (
            "Create account",
            {
                "classes": ("wide",),
                "fields": (
                    "username",
                    "email",
                    "phone_number",
                    "password1",
                    "password2",
                    "is_staff",
                    "is_active",
                ),
            },
        ),
    )

@admin.register(CustomerAddress)
class CustomerAddressAdmin(admin.ModelAdmin):
    list_display = (
        "recipient_name",
        "recipient_phone",
        "province",
        "city",
        "postal_code",
        "is_default",
        "user",
    )

    list_filter = ("province", "is_default")
    search_fields = (
        "recipient_name",
        "recipient_phone",
        "postal_code",
        "city",
        "user__email",
    )
    readonly_fields = ("created_at", "updated_at")