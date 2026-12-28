
from django.contrib import admin
from django.utils.html import format_html

from apps.storefront.models import (
    HomepageBanner,
    HomepageHero,
    HomepageSection,
    StorefrontSettings,
)


@admin.register(StorefrontSettings)
class StorefrontSettingsAdmin(admin.ModelAdmin):
    fieldsets = (
        (
            "هویت برند",
            {
                "fields": (
                    "store_name",
                    "brand_name_latin",
                    "tagline",
                    "description",
                    "footer_description",
                    "logo",
                    "favicon",
                )
            },
        ),
        (
            "ظاهر فروشگاه",
            {
                "fields": (
                    "primary_color",
                    "primary_hover_color",
                    "primary_soft_color",
                    "accent_color",
                    "font_family",
                    "default_theme",
                    "allow_customer_theme_override",
                )
            },
        ),
        (
            "نوار اطلاع‌رسانی",
            {
                "fields": (
                    "announcement_enabled",
                    "announcement_text",
                )
            },
        ),
        (
            "اطلاعات تماس",
            {
                "fields": (
                    "contact_phone",
                    "contact_email",
                    "contact_address",
                )
            },
        ),
        (
            "شبکه‌های اجتماعی",
            {
                "fields": (
                    "instagram_url",
                    "telegram_url",
                    "whatsapp_url",
                )
            },
        ),
        (
            "اطلاعات سیستمی",
            {"fields": ("updated_at",)},
        ),
    )

    readonly_fields = ("updated_at",)

    def has_add_permission(self, request):
        return not StorefrontSettings.objects.filter(pk=1).exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        return super().get_queryset(request).filter(pk=1)


@admin.register(HomepageHero)
class HomepageHeroAdmin(admin.ModelAdmin):
    fieldsets = (
        (
            "محتوای اصلی",
            {
                "fields": (
                    "eyebrow",
                    "title",
                    "highlight_text",
                    "description",
                    "image",
                    "is_active",
                )
            },
        ),
        (
            "دکمه اصلی",
            {"fields": ("button_text", "button_url")},
        ),
        (
            "دکمه دوم",
            {
                "fields": (
                    "secondary_button_text",
                    "secondary_button_url",
                )
            },
        ),
        (
            "اطلاعات سیستمی",
            {"fields": ("updated_at",)},
        ),
    )
    readonly_fields = ("updated_at",)

    def has_add_permission(self, request):
        return not HomepageHero.objects.filter(pk=1).exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        return super().get_queryset(request).filter(pk=1)


@admin.register(HomepageBanner)
class HomepageBannerAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "preview",
        "is_active",
        "sort_order",
        "starts_at",
        "ends_at",
    )
    list_editable = ("is_active", "sort_order")
    list_filter = ("is_active",)
    search_fields = ("title", "subtitle")
    readonly_fields = ("preview", "created_at", "updated_at")
    ordering = ("sort_order", "-created_at")

    fieldsets = (
        (
            "محتوای بنر",
            {
                "fields": (
                    "title",
                    "subtitle",
                    "image",
                    "preview",
                    "link_url",
                    "button_text",
                )
            },
        ),
        (
            "نمایش و زمان‌بندی",
            {
                "fields": (
                    "is_active",
                    "sort_order",
                    "starts_at",
                    "ends_at",
                )
            },
        ),
        (
            "اطلاعات سیستمی",
            {"fields": ("created_at", "updated_at")},
        ),
    )

    @admin.display(description="پیش‌نمایش")
    def preview(self, obj):
        if obj and obj.image:
            return format_html(
                '<img src="{}" style="max-width:180px;max-height:90px;'
                'object-fit:contain;border-radius:8px;" />',
                obj.image.url,
            )
        return "تصویری ثبت نشده است"


@admin.register(HomepageSection)
class HomepageSectionAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "section_type",
        "is_enabled",
        "sort_order",
        "item_limit",
    )
    list_editable = ("is_enabled", "sort_order", "item_limit")
    list_filter = ("section_type", "is_enabled")
    search_fields = ("title", "subtitle")
    ordering = ("sort_order", "id")

    fieldsets = (
        (
            "محتوا",
            {
                "fields": (
                    "title",
                    "subtitle",
                    "section_type",
                )
            },
        ),
        (
            "تنظیمات نمایش",
            {
                "fields": (
                    "is_enabled",
                    "sort_order",
                    "item_limit",
                    "show_view_all",
                    "view_all_text",
                    "view_all_url",
                )
            },
        ),
    )
