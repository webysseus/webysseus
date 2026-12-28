from django.contrib import admin

from .models import Cart, CartItem


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    readonly_fields = (
        "product",
        "variant",
        "quantity",
        "created_at",
        "updated_at",
    )
    can_delete = False


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "user__email",
        "user__phone_number",
        "user__display_name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    inlines = [CartItemInline]


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "cart",
        "product",
        "variant",
        "quantity",
        "created_at",
    )

    list_select_related = (
        "cart",
        "cart__user",
        "product",
        "variant",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )