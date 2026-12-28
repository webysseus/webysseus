from django.contrib import admin

from .models import Article, ArticleCategory, Page, Redirect


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "slug",
        "status",
        "published_at",
        "updated_at",
    )

    list_filter = ("status", "no_index")
    search_fields = ("title", "slug", "content")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at", "updated_at")

    fieldsets = (
        ("محتوا", {
            "fields": (
                "title",
                "slug",
                "excerpt",
                "content",
                "sections",
                "status",
                "published_at",
            )
        }),
        ("تنظیمات SEO", {
            "fields": (
                "meta_title",
                "meta_description",
                "canonical_url",
                "og_image",
                "no_index",
            )
        }),
        ("اطلاعات سیستمی", {
            "fields": ("created_at", "updated_at"),
        }),
    )


@admin.register(ArticleCategory)
class ArticleCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "author",
        "status",
        "published_at",
    )

    list_filter = ("status", "category", "no_index")
    search_fields = ("title", "slug", "excerpt", "content")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at", "updated_at")

    fieldsets = (
        ("محتوا", {
            "fields": (
                "title",
                "slug",
                "category",
                "excerpt",
                "content",
                "cover_image",
                "author",
                "status",
                "published_at",
            )
        }),
        ("تنظیمات SEO", {
            "fields": (
                "meta_title",
                "meta_description",
                "canonical_url",
                "no_index",
            )
        }),
        ("اطلاعات سیستمی", {
            "fields": ("created_at", "updated_at"),
        }),
    )


@admin.register(Redirect)
class RedirectAdmin(admin.ModelAdmin):
    list_display = (
        "source_path",
        "destination_path",
        "redirect_type",
        "is_active",
    )

    list_filter = ("redirect_type", "is_active")
    search_fields = ("source_path", "destination_path")