from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.orders.models import Order
from apps.shipping.models import Shipment, ShipmentEvent
from apps.shipping.notifications import send_shipment_notification

from apps.notifications.services import notify_customer
from apps.notifications.models import Notification


def _record_event(shipment, status, description, user=None, location="", staff_note=""):
    return ShipmentEvent.objects.create(
        shipment=shipment,
        status=status,
        description=description,
        location=location,
        staff_note=staff_note,
        created_by=user,
    )


@transaction.atomic
def start_order_processing(order, user=None):
    """
    Move a successfully paid order into processing.
    """
    order = Order.objects.select_for_update().get(pk=order.pk)

    if order.status != Order.Status.PAID:
        raise ValidationError(
            "فقط سفارش‌های پرداخت‌شده را می‌توان وارد مرحله آماده‌سازی کرد."
        )

    order.status = Order.Status.PROCESSING
    order.save(update_fields=["status", "updated_at"])

    notify_customer(
        user=order.user,
        category=Notification.Category.ORDER,
        title="سفارش وارد مرحله آماده‌سازی شد",
        message=f"سفارش {order.order_number} در حال آماده‌سازی است.",
        target_url=f"/orders/{order.order_number}/",
        idempotency_key=f"order-processing-{order.pk}",
    )

    return order


@transaction.atomic
def create_shipment(order, carrier_name="", tracking_code="", user=None):
    """
    Create one shipment for an order that is being prepared.
    """
    order = Order.objects.select_for_update().get(pk=order.pk)

    if order.status != Order.Status.PROCESSING:
        raise ValidationError(
            "برای ایجاد مرسوله، سفارش باید در وضعیت آماده‌سازی باشد."
        )

    if hasattr(order, "shipment"):
        raise ValidationError("برای این سفارش قبلاً مرسوله ایجاد شده است.")

    shipment = Shipment.objects.create(
        order=order,
        carrier_name=carrier_name.strip(),
        tracking_code=tracking_code.strip(),
        status=Shipment.Status.PREPARING,
    )

    _record_event(
        shipment=shipment,
        status=Shipment.Status.PREPARING,
        description="سفارش برای ارسال آماده می‌شود.",
        user=user,
    )

    return shipment


@transaction.atomic
def dispatch_shipment(
    shipment,
    carrier_name=None,
    tracking_code=None,
    user=None,
):
    """
    Mark a shipment as handed to its carrier and update the order.
    """
    shipment = Shipment.objects.select_for_update().select_related(
        "order",
        "order__user",
    ).get(pk=shipment.pk)

    order = Order.objects.select_for_update().get(pk=shipment.order_id)

    if shipment.status not in (
        Shipment.Status.PREPARING,
        Shipment.Status.EXCEPTION,
    ):
        raise ValidationError("وضعیت فعلی مرسوله اجازه ارسال مجدد نمی‌دهد.")

    if order.status != Order.Status.PROCESSING:
        raise ValidationError("وضعیت سفارش برای ارسال معتبر نیست.")

    if carrier_name is not None:
        shipment.carrier_name = carrier_name.strip()

    if tracking_code is not None:
        shipment.tracking_code = tracking_code.strip()

    if not shipment.carrier_name:
        raise ValidationError("نام شرکت حمل را وارد کنید.")

    if not shipment.tracking_code:
        raise ValidationError("کد رهگیری را وارد کنید.")

    now = timezone.now()

    shipment.status = Shipment.Status.SHIPPED
    shipment.shipped_at = now
    shipment.save(
        update_fields=[
            "carrier_name",
            "tracking_code",
            "status",
            "shipped_at",
            "updated_at",
        ]
    )

    order.status = Order.Status.SHIPPED
    order.shipped_at = now
    order.save(update_fields=["status", "shipped_at", "updated_at"])

    _record_event(
        shipment=shipment,
        status=Shipment.Status.SHIPPED,
        description="مرسوله به شرکت حمل تحویل داده شد.",
        user=user,
    )

    notify_customer(
        user=order.user,
        category=Notification.Category.SHIPPING,
        title="سفارش شما ارسال شد",
        message=(
            f"سفارش {order.order_number} ارسال شد.\n"
            f"شرکت حمل: {shipment.carrier_name}\n"
            f"کد رهگیری: {shipment.tracking_code}"
        ),
        target_url=f"/orders/{order.order_number}/",
        idempotency_key=f"shipment-dispatched-{shipment.pk}",
    )

    transaction.on_commit(
        lambda: send_shipment_notification(
            order,
            "سفارش شما ارسال شد",
            (
                f"سفارش {order.order_number} ارسال شد.\n"
                f"شرکت حمل: {shipment.carrier_name}\n"
                f"کد رهگیری: {shipment.tracking_code}"
            ),
        )
    )

    return shipment


@transaction.atomic
def update_shipment_status(
    shipment,
    new_status,
    description,
    user=None,
    location="",
    staff_note="",
):
    """
    Record a carrier progress event and synchronize the order status.
    """
    shipment = Shipment.objects.select_for_update().select_related(
        "order",
        "order__user",
    ).get(pk=shipment.pk)

    order = Order.objects.select_for_update().get(pk=shipment.order_id)

    allowed_transitions = {
        Shipment.Status.SHIPPED: {
            Shipment.Status.IN_TRANSIT,
            Shipment.Status.DELIVERED,
            Shipment.Status.EXCEPTION,
            Shipment.Status.RETURNED,
        },
        Shipment.Status.IN_TRANSIT: {
            Shipment.Status.DELIVERED,
            Shipment.Status.EXCEPTION,
            Shipment.Status.RETURNED,
        },
        Shipment.Status.EXCEPTION: {
            Shipment.Status.IN_TRANSIT,
            Shipment.Status.DELIVERED,
            Shipment.Status.RETURNED,
        },
    }

    if new_status not in Shipment.Status.values:
        raise ValidationError("وضعیت مرسوله معتبر نیست.")

    if new_status not in allowed_transitions.get(shipment.status, set()):
        raise ValidationError("تغییر وضعیت انتخاب‌شده مجاز نیست.")

    if not description.strip():
        raise ValidationError("شرح رویداد الزامی است.")

    now = timezone.now()

    shipment.status = new_status

    update_fields = ["status", "updated_at"]

    if new_status == Shipment.Status.DELIVERED:
        shipment.delivered_at = now
        update_fields.append("delivered_at")

        order.status = Order.Status.DELIVERED
        order.delivered_at = now
        order.save(
            update_fields=["status", "delivered_at", "updated_at"]
        )

    elif new_status == Shipment.Status.RETURNED:
        # Keep the order status unchanged here. Returns require a
        # separate returns/refunds workflow.
        pass

    shipment.save(update_fields=update_fields)

    _record_event(
        shipment=shipment,
        status=new_status,
        description=description.strip(),
        user=user,
        location=location.strip(),
        staff_note=staff_note.strip(),
    )

    status_titles = {
        Shipment.Status.IN_TRANSIT: "مرسوله در مسیر است",
        Shipment.Status.EXCEPTION: "در ارسال سفارش مشکلی پیش آمده",
        Shipment.Status.DELIVERED: "سفارش شما تحویل داده شد",
        Shipment.Status.RETURNED: "مرسوله به فرستنده بازگشته است",
    }

    notify_customer(
        user=order.user,
        category=Notification.Category.SHIPPING,
        title=status_titles.get(new_status, "به‌روزرسانی وضعیت ارسال"),
        message=(
            f"وضعیت ارسال سفارش {order.order_number} تغییر کرد.\n"
            f"{description.strip()}"
        ),
        target_url=f"/orders/{order.order_number}/",
        idempotency_key=f"shipment-status-{shipment.pk}-{new_status}-{shipment.updated_at.isoformat()}",
    )

    if new_status == Shipment.Status.DELIVERED:
        transaction.on_commit(
            lambda: send_shipment_notification(
                order,
                "سفارش شما تحویل داده شد",
                f"سفارش {order.order_number} با موفقیت تحویل داده شد.",
            )
        )

    return shipment