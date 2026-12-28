from apps.orders.models import Order, OrderItem


ELIGIBLE_ORDER_STATUSES = [
    Order.Status.PAID,
    Order.Status.PROCESSING,
    Order.Status.SHIPPED,
    Order.Status.DELIVERED,
]


def has_verified_purchase(user, product):
    """
    Return True only if this customer has an eligible order
    containing the actual product.

    Cancelled, expired, and unpaid orders do not qualify.
    """

    if not user or not user.is_authenticated:
        return False

    return OrderItem.objects.filter(
        order__user=user,
        order__status__in=ELIGIBLE_ORDER_STATUSES,
        product=product,
    ).exists()


def refresh_verified_purchase(review):
    """
    Recalculate the purchase badge when a review is saved.
    """

    review.is_verified_purchase = has_verified_purchase(
        review.user,
        review.product,
    )

    return review