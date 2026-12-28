from .models import WishlistItem


def wishlist_context(request):
    """
    Make saved product IDs and wishlist count available globally.

    The IDs are used by product cards and product detail pages
    to display the correct Save/Remove button state.
    """

    if not request.user.is_authenticated:
        return {
            "wishlist_product_ids": set(),
            "wishlist_count": 0,
        }

    product_ids = set(
        WishlistItem.objects.filter(
            user=request.user
        ).values_list("product_id", flat=True)
    )

    return {
        "wishlist_product_ids": product_ids,
        "wishlist_count": len(product_ids),
    }