from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.catalog.models import Product, ProductVariant

from .services import (
    add_to_cart,
    get_cart_summary,
    remove_guest_cart_item,
    remove_user_cart_item,
    update_guest_cart_item,
    update_user_cart_item,
)


def cart_detail(request):
    """Display the current customer's shopping cart."""

    context = get_cart_summary(request)

    return render(
        request,
        "cart/cart_detail.html",
        context,
    )


@require_POST
def cart_add(request, product_id):
    """Add a published product and optional variant to the cart."""

    product = get_object_or_404(
        Product,
        pk=product_id,
        status=Product.Status.PUBLISHED,
    )

    variant = None
    variant_id = request.POST.get("variant_id", "").strip()

    if variant_id:
        variant = get_object_or_404(
            ProductVariant,
            pk=variant_id,
            product=product,
            is_active=True,
        )

    try:
        quantity = int(request.POST.get("quantity", "1"))

        add_to_cart(
            request=request,
            product=product,
            variant=variant,
            quantity=quantity,
        )

    except ValueError:
        messages.error(request, "تعداد واردشده معتبر نیست.")

    except ValidationError as error:
        messages.error(request, " ".join(error.messages))

    else:
        messages.success(
            request,
            "محصول با موفقیت به سبد خرید اضافه شد.",
        )

    return redirect("cart:detail")


@require_POST
def cart_update(request):
    """Update an existing cart item's quantity."""

    try:
        quantity = int(request.POST.get("quantity", "1"))
        item_key = request.POST.get("item_key", "").strip()

        if not item_key:
            raise ValidationError("قلم سبد خرید مشخص نشده است.")

        if request.user.is_authenticated:
            update_user_cart_item(
                user=request.user,
                item_id=int(item_key),
                quantity=quantity,
            )
        else:
            update_guest_cart_item(
                request=request,
                key=item_key,
                quantity=quantity,
            )

    except (ValueError, TypeError):
        messages.error(request, "اطلاعات تعداد معتبر نیست.")

    except ValidationError as error:
        messages.error(request, " ".join(error.messages))

    else:
        messages.success(request, "سبد خرید به‌روزرسانی شد.")

    return redirect("cart:detail")


@require_POST
def cart_remove(request):
    """Remove an item from the current cart."""

    item_key = request.POST.get("item_key", "").strip()

    if not item_key:
        return HttpResponseBadRequest("شناسه قلم معتبر نیست.")

    if request.user.is_authenticated:
        try:
            removed = remove_user_cart_item(
                user=request.user,
                item_id=int(item_key),
            )
        except (ValueError, TypeError):
            removed = False
    else:
        removed = remove_guest_cart_item(
            request=request,
            key=item_key,
        )

    if removed:
        messages.success(request, "محصول از سبد خرید حذف شد.")
    else:
        messages.error(request, "قلم موردنظر پیدا نشد.")

    return redirect("cart:detail")