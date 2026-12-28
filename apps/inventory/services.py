
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from .models import (
    StockLevel,
    StockMovement,
    StockReservation,
    StockTransfer,
    StockTransferLine,
)


def _record_movement(
    *,
    stock_level,
    movement_type,
    quantity_delta=0,
    reserved_delta=0,
    reference="",
    notes="",
    user=None,
):
    """Create the audit record for an inventory operation."""

    return StockMovement.objects.create(
        stock_level=stock_level,
        movement_type=movement_type,
        quantity_delta=quantity_delta,
        reserved_delta=reserved_delta,
        reference=reference,
        notes=notes,
        created_by=user,
    )


@transaction.atomic
def adjust_stock(
    *,
    stock_level,
    delta,
    notes,
    user=None,
    reference="",
):
    """
    Adjust on-hand stock.

    Positive delta adds stock.
    Negative delta removes stock.

    A conditional UPDATE prevents removing reserved units.
    """

    if delta == 0:
        raise ValidationError("مقدار اصلاح موجودی نمی‌تواند صفر باشد.")

    filters = {"pk": stock_level.pk}

    if delta < 0:
        filters["on_hand__gte"] = (
            F("reserved_quantity") + abs(delta)
        )

    updated = StockLevel.objects.filter(**filters).update(
        on_hand=F("on_hand") + delta,
    )

    if updated != 1:
        raise ValidationError(
            "موجودی کافی نیست یا مقدار اصلاح با رزروهای فعال تداخل دارد."
        )

    stock_level.refresh_from_db()

    _record_movement(
        stock_level=stock_level,
        movement_type=StockMovement.MovementType.ADJUSTMENT,
        quantity_delta=delta,
        reference=reference,
        notes=notes,
        user=user,
    )

    return stock_level


@transaction.atomic
def receive_stock(
    *,
    stock_level,
    quantity,
    reference="",
    notes="",
    user=None,
):
    """Receive purchased or otherwise incoming stock."""

    if quantity <= 0:
        raise ValidationError("مقدار ورود باید بیشتر از صفر باشد.")

    StockLevel.objects.filter(pk=stock_level.pk).update(
        on_hand=F("on_hand") + quantity,
    )

    stock_level.refresh_from_db()

    _record_movement(
        stock_level=stock_level,
        movement_type=StockMovement.MovementType.RECEIPT,
        quantity_delta=quantity,
        reference=reference,
        notes=notes,
        user=user,
    )

    return stock_level


@transaction.atomic
def reserve_stock(
    *,
    stock_level,
    quantity,
    reference,
    expires_at=None,
    user=None,
):
    """
    Reserve available stock.

    This operation does not reduce on_hand.
    It increases reserved_quantity.
    """

    if quantity <= 0:
        raise ValidationError("مقدار رزرو باید بیشتر از صفر باشد.")

    if not reference.strip():
        raise ValidationError("شناسه رزرو الزامی است.")

    if expires_at and expires_at <= timezone.now():
        raise ValidationError("زمان انقضای رزرو باید در آینده باشد.")

    updated = StockLevel.objects.filter(
        pk=stock_level.pk,
        on_hand__gte=F("reserved_quantity") + quantity,
    ).update(
        reserved_quantity=F("reserved_quantity") + quantity,
    )

    if updated != 1:
        raise ValidationError("موجودی قابل رزرو کافی نیست.")

    stock_level.refresh_from_db()

    reservation = StockReservation.objects.create(
        stock_level=stock_level,
        reference=reference,
        quantity=quantity,
        expires_at=expires_at,
    )

    _record_movement(
        stock_level=stock_level,
        movement_type=StockMovement.MovementType.RESERVATION,
        reserved_delta=quantity,
        reference=reference,
        user=user,
    )

    return reservation


@transaction.atomic
def release_reservation(*, reservation, user=None):
    """Release an active reservation without changing physical stock."""

    reservation = StockReservation.objects.get(pk=reservation.pk)

    if reservation.status != StockReservation.Status.ACTIVE:
        raise ValidationError("این رزرو دیگر فعال نیست.")

    updated = StockLevel.objects.filter(
        pk=reservation.stock_level_id,
        reserved_quantity__gte=reservation.quantity,
    ).update(
        reserved_quantity=F("reserved_quantity") - reservation.quantity,
    )

    if updated != 1:
        raise ValidationError("موجودی رزروشده با اطلاعات رزرو هماهنگ نیست.")

    reservation.status = StockReservation.Status.RELEASED
    reservation.save(update_fields=["status", "updated_at"])

    reservation.stock_level.refresh_from_db()

    _record_movement(
        stock_level=reservation.stock_level,
        movement_type=StockMovement.MovementType.RELEASE,
        reserved_delta=-reservation.quantity,
        reference=reservation.reference,
        user=user,
    )

    return reservation


@transaction.atomic
def consume_reservation(*, reservation, user=None):
    """
    Complete a reservation as a sale.

    Both on-hand and reserved quantities decrease.
    """

    reservation = StockReservation.objects.get(pk=reservation.pk)

    if reservation.status != StockReservation.Status.ACTIVE:
        raise ValidationError("این رزرو فعال نیست.")

    if (
        reservation.expires_at
        and reservation.expires_at <= timezone.now()
    ):
        raise ValidationError("زمان این رزرو به پایان رسیده است.")

    updated = StockLevel.objects.filter(
        pk=reservation.stock_level_id,
        on_hand__gte=reservation.quantity,
        reserved_quantity__gte=reservation.quantity,
    ).update(
        on_hand=F("on_hand") - reservation.quantity,
        reserved_quantity=F("reserved_quantity") - reservation.quantity,
    )

    if updated != 1:
        raise ValidationError("موجودی برای تکمیل رزرو کافی نیست.")

    reservation.status = StockReservation.Status.CONSUMED
    reservation.save(update_fields=["status", "updated_at"])

    reservation.stock_level.refresh_from_db()

    _record_movement(
        stock_level=reservation.stock_level,
        movement_type=StockMovement.MovementType.SALE,
        quantity_delta=-reservation.quantity,
        reserved_delta=-reservation.quantity,
        reference=reservation.reference,
        user=user,
    )

    return reservation


@transaction.atomic
def expire_reservations(*, now=None):
    """
    Release expired reservations.

    This can later be called by a scheduled background task.
    """

    now = now or timezone.now()

    expired_ids = list(
        StockReservation.objects.filter(
            status=StockReservation.Status.ACTIVE,
            expires_at__lte=now,
        ).values_list("pk", flat=True)
    )

    released = 0

    for reservation_id in expired_ids:
        reservation = StockReservation.objects.get(pk=reservation_id)

        release_reservation(reservation=reservation)
        released += 1

    return released


@transaction.atomic
def dispatch_transfer(*, transfer):
    """
    Dispatch all transfer lines from the source warehouse.

    The destination stock is increased only when the receiving
    warehouse confirms delivery.
    """

    transfer = StockTransfer.objects.get(pk=transfer.pk)

    if transfer.status != StockTransfer.Status.DRAFT:
        raise ValidationError("فقط انتقال پیش‌نویس قابل ارسال است.")

    lines = list(
        transfer.lines.select_related(
            "source_stock",
            "destination_stock",
        )
    )

    if not lines:
        raise ValidationError("انتقال باید حداقل یک قلم داشته باشد.")

    # Claim the transfer before processing its lines.
    claimed = StockTransfer.objects.filter(
        pk=transfer.pk,
        status=StockTransfer.Status.DRAFT,
    ).update(status=StockTransfer.Status.IN_TRANSIT)

    if claimed != 1:
        raise ValidationError("وضعیت انتقال تغییر کرده است.")

    for line in lines:
        line.full_clean()

        updated = StockLevel.objects.filter(
            pk=line.source_stock_id,
            on_hand__gte=F("reserved_quantity") + line.quantity,
        ).update(
            on_hand=F("on_hand") - line.quantity,
        )

        if updated != 1:
            raise ValidationError(
                f"موجودی کافی برای انتقال قلم {line.pk} وجود ندارد."
            )

        line.source_stock.refresh_from_db()

        _record_movement(
            stock_level=line.source_stock,
            movement_type=StockMovement.MovementType.TRANSFER_OUT,
            quantity_delta=-line.quantity,
            reference=transfer.reference,
        )

    transfer.refresh_from_db()
    return transfer


@transaction.atomic
def receive_transfer(*, transfer):
    """Receive all items of an in-transit transfer."""

    transfer = StockTransfer.objects.get(pk=transfer.pk)

    if transfer.status != StockTransfer.Status.IN_TRANSIT:
        raise ValidationError("این انتقال در وضعیت قابل دریافت نیست.")

    lines = list(
        transfer.lines.select_related(
            "source_stock",
            "destination_stock",
        )
    )

    if not lines:
        raise ValidationError("انتقال هیچ قلمی ندارد.")

    claimed = StockTransfer.objects.filter(
        pk=transfer.pk,
        status=StockTransfer.Status.IN_TRANSIT,
    ).update(status=StockTransfer.Status.RECEIVED)

    if claimed != 1:
        raise ValidationError("وضعیت انتقال تغییر کرده است.")

    for line in lines:
        StockLevel.objects.filter(
            pk=line.destination_stock_id
        ).update(
            on_hand=F("on_hand") + line.quantity,
        )

        line.destination_stock.refresh_from_db()

        _record_movement(
            stock_level=line.destination_stock,
            movement_type=StockMovement.MovementType.TRANSFER_IN,
            quantity_delta=line.quantity,
            reference=transfer.reference,
        )

    transfer.refresh_from_db()
    return transfer
