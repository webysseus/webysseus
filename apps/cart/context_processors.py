from .services import get_cart_summary


def cart_context(request):
    """Expose the current cart count to storefront templates."""

    try:
        summary = get_cart_summary(request)
    except Exception:
        # A cart display should not break the entire storefront.
        summary = {
            "cart_count": 0,
            "cart_subtotal_rial": 0,
        }

    return {
        "cart_count": summary["cart_count"],
    }