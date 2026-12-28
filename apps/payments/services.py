from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.inventory.models import StockReservation
from apps.inventory.services import consume_reservation
from apps.orders.models import Order

from .gateways.registry import get_active_gateway
from .models import Payment


def start_order_payment(*, order, user, callback_url):
    """Create a payment attempt for an eligible order."""

    if order.user_id != user.pk:
        raise ValidationError("این سفارش متعلق به شما نیست.")

    if order.status != Order.Status.PENDING_PAYMENT:
        raise ValidationError("این سفارش در وضعیت قابل پرداخت نیست.")

    if order.expires_at <= timezone.now():
        raise ValidationError("مهلت پرداخت این سفارش به پایان رسیده است.")

    if not order.shipping_cost_is_confirmed:
        raise ValidationError(
            "هزینه ارسال سفارش هنوز تأیید نشده است."
        )

    amount_rial = order.subtotal_rial + order.shipping_cost_rial

    if amount_rial <= 0:
        raise ValidationError("مبلغ سفارش معتبر نیست.")

    provider, gateway = get_active_gateway()

    payment = Payment.objects.create(
        order=order,
        provider=provider,
        amount_rial=amount_rial,
    )

    result = gateway.request_payment(
        amount_rial=amount_rial,
        callback_url=callback_url,
        description=f"پرداخت سفارش {order.order_number}",
        mobile=getattr(user, "phone_number", "") or "",
        email=getattr(user, "email", "") or "",
    )

    if not result.success:
        payment.status = Payment.Status.FAILED
        payment.failure_code = result.error_code
        payment.failure_message = result.error_message
        payment.gateway_response = result.raw_response or {}
        payment.save(
            update_fields=[
                "status",
                "failure_code",
                "failure_message",
                "gateway_response",
                "updated_at",
            ]
        )

        raise ValidationError(result.error_message)

    payment.authority = result.authority
    payment.gateway_response = result.raw_response or {}
    payment.save(
        update_fields=[
            "authority",
            "gateway_response",
            "updated_at",
        ]
    )

    return payment, result.redirect_url


@transaction.atomic
def finalize_verified_payment(*, payment, verification):
    """
    Mark an order paid exactly once and consume its stock reservations.

    The conditional database updates are important for SQLite:
    select_for_update() does not provide row locking there.
    """

    payment = Payment.objects.get(pk=payment.pk)

    if payment.status == Payment.Status.SUCCEEDED:
        return "already_paid"

    if payment.status != Payment.Status.PENDING:
        return "not_pending"

    order = Order.objects.get(pk=payment.order_id)

    if order.status != Order.Status.PENDING_PAYMENT:
        payment.status = Payment.Status.REVIEW
        payment.failure_code = "order_not_pending"
        payment.failure_message = (
            "پرداخت توسط درگاه تأیید شده، اما سفارش دیگر در وضعیت پرداخت نیست."
        )
        payment.gateway_response = verification.raw_response or {}
        payment.save(
            update_fields=[
                "status",
                "failure_code",
                "failure_message",
                "gateway_response",
                "updated_at",
            ]
        )
        return "needs_review"

    if order.expires_at <= timezone.now():
        payment.status = Payment.Status.REVIEW
        payment.failure_code = "order_expired"
        payment.failure_message = (
            "پرداخت پس از پایان مهلت سفارش تأیید شده است."
        )
        payment.gateway_response = verification.raw_response or {}
        payment.save(
            update_fields=[
                "status",
                "failure_code",
                "failure_message",
                "gateway_response",
                "updated_at",
            ]
        )
        return "needs_review"

    # One successful payment is allowed to transition the order.
    updated = Order.objects.filter(
        pk=order.pk,
        status=Order.Status.PENDING_PAYMENT,
    ).update(
        status=Order.Status.PAID,
        paid_at=timezone.now(),
        updated_at=timezone.now(),
    )

    if updated != 1:
        return "not_pending"

    # Consume every active reservation belonging to this order.
    reservations = StockReservation.objects.filter(
        reference=order.order_number,
        status=StockReservation.Status.ACTIVE,
    )

    for reservation in reservations:
        consume_reservation(reservation=reservation)

    payment.status = Payment.Status.SUCCEEDED
    payment.reference_id = verification.reference_id
    payment.card_pan = verification.card_pan
    payment.verified_at = timezone.now()
    payment.gateway_response = verification.raw_response or {}

    payment.save(
        update_fields=[
            "status",
            "reference_id",
            "card_pan",
            "verified_at",
            "gateway_response",
            "updated_at",
        ]
    )

    return "paid"