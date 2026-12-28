from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone

from .models import Coupon


def get_coupon_usage_queryset(coupon):
    """
    Return orders that currently consume a coupon usage.

    Paid and completed orders always count.
    Pending orders count only while their payment reservation
    remains valid.
    Cancelled and expired orders do not count.
    """

    from apps.orders.models import Order

    now = timezone.now()

    active_statuses = [
        Order.Status.PENDING_PAYMENT,
        Order.Status.PAID,
        Order.Status.PROCESSING,
        Order.Status.SHIPPED,
        Order.Status.DELIVERED,
    ]

    return Order.objects.filter(
        coupon=coupon,
        status__in=active_statuses,
    ).filter(
        Q(status__in=[
            Order.Status.PAID,
            Order.Status.PROCESSING,
            Order.Status.SHIPPED,
            Order.Status.DELIVERED,
        ])
        | Q(expires_at__gt=now)
    )


def validate_coupon(*, code, user, subtotal_rial):
    """Validate a coupon and return its discount amount."""

    if not code:
        raise ValidationError("لطفاً کد تخفیف را وارد کنید.")

    if subtotal_rial <= 0:
        raise ValidationError("سبد خرید شما خالی است.")

    normalized_code = code.strip().upper()

    coupon = Coupon.objects.filter(
        code=normalized_code,
        is_active=True,
    ).first()

    if coupon is None:
        raise ValidationError(
            "کد تخفیف واردشده معتبر نیست."
        )

    now = timezone.now()

    if now < coupon.valid_from:
        raise ValidationError(
            "زمان استفاده از این کد تخفیف هنوز شروع نشده است."
        )

    if now >= coupon.valid_until:
        raise ValidationError(
            "اعتبار این کد تخفیف به پایان رسیده است."
        )

    if subtotal_rial < coupon.minimum_subtotal_rial:
        raise ValidationError(
            f"حداقل مبلغ خرید برای استفاده از این کد "
            f"{coupon.minimum_subtotal_rial:,} ریال است."
        )

    usage = get_coupon_usage_queryset(coupon)

    if coupon.maximum_uses is not None:
        if usage.count() >= coupon.maximum_uses:
            raise ValidationError(
                "ظرفیت استفاده از این کد تخفیف تکمیل شده است."
            )

    if coupon.maximum_uses_per_customer is not None:
        customer_usage = usage.filter(user=user).count()

        if customer_usage >= coupon.maximum_uses_per_customer:
            raise ValidationError(
                "شما قبلاً به حداکثر تعداد مجاز از این کد استفاده کرده‌اید."
            )

    discount = coupon.calculate_discount(subtotal_rial)

    if discount <= 0:
        raise ValidationError(
            "مبلغ تخفیف این کد قابل اعمال نیست."
        )

    return coupon, discount