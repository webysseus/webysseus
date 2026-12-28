from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.catalog.models import Product
from .models import WishlistItem


def _safe_next_url(request, fallback):
    """
    Accept a next URL only if it points to this site's host.
    Prevents external redirect vulnerabilities.
    """
    from django.utils.http import url_has_allowed_host_and_scheme

    next_url = request.POST.get("next", "")

    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url

    return fallback


@login_required(login_url="accounts:phone_login")
@require_POST
def toggle_wishlist(request, product_id):
    """Add a product to or remove it from the customer's wishlist."""

    product = get_object_or_404(
        Product,
        pk=product_id,
        status=Product.Status.PUBLISHED,
    )

    item, created = WishlistItem.objects.get_or_create(
        user=request.user,
        product=product,
    )

    if created:
        messages.success(request, "محصول به علاقه‌مندی‌های شما اضافه شد.")
    else:
        item.delete()
        messages.success(request, "محصول از علاقه‌مندی‌های شما حذف شد.")

    return redirect(
        _safe_next_url(
            request,
            fallback="wishlist:my_wishlist",
        )
    )


@login_required(login_url="accounts:phone_login")
def my_wishlist(request):
    """Display the current customer's saved products."""

    items = (
        WishlistItem.objects.filter(user=request.user)
        .select_related(
            "product",
            "product__primary_category",
        )
        .prefetch_related("product__images")
    )

    return render(
        request,
        "wishlist/my_wishlist.html",
        {"wishlist_items": items},
    )


@login_required(login_url="accounts:phone_login")
@require_POST
def remove_wishlist_item(request, product_id):
    """Remove one product without affecting other customers' lists."""

    item = get_object_or_404(
        WishlistItem,
        user=request.user,
        product_id=product_id,
    )
    item.delete()

    messages.success(request, "محصول از علاقه‌مندی‌های شما حذف شد.")

    return redirect("wishlist:my_wishlist")