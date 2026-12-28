from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.catalog.models import Product, ProductVariant


class Cart(models.Model):
    """
    A persistent cart belonging to one registered customer.

    Guest carts are stored in the user's session.
    When a guest signs in, the session cart is merged into this cart.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="shopping_cart",
        verbose_name="مشتری",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "سبد خرید"
        verbose_name_plural = "سبدهای خرید"

    def __str__(self):
        return f"سبد خرید {self.user}"


class CartItem(models.Model):
    """One product or product variant inside a cart."""

    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="سبد خرید",
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="cart_items",
        verbose_name="محصول",
    )

    variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="cart_items",
        verbose_name="تنوع محصول",
    )

    quantity = models.PositiveIntegerField(
        default=1,
        verbose_name="تعداد",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name = "قلم سبد خرید"
        verbose_name_plural = "اقلام سبد خرید"

        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gte=1),
                name="cart_item_quantity_at_least_one",
            ),
            models.UniqueConstraint(
                fields=["cart", "product"],
                condition=Q(variant__isnull=True),
                name="unique_cart_product_without_variant",
            ),
            models.UniqueConstraint(
                fields=["cart", "product", "variant"],
                condition=Q(variant__isnull=False),
                name="unique_cart_product_variant",
            ),
        ]

    def clean(self):
        super().clean()

        if self.quantity < 1:
            raise ValidationError({
                "quantity": "تعداد محصول باید حداقل یک عدد باشد."
            })

        if self.variant_id and self.product_id:
            if self.variant.product_id != self.product_id:
                raise ValidationError({
                    "variant": "این تنوع متعلق به محصول انتخاب‌شده نیست."
                })

    @property
    def unit_price_rial(self):
        """Return the current price, not a browser-submitted price."""

        if self.variant_id and self.variant.price_rial is not None:
            return self.variant.price_rial

        return self.product.price_rial

    @property
    def line_total_rial(self):
        return self.unit_price_rial * self.quantity

    def __str__(self):
        return f"{self.product.name} × {self.quantity}"