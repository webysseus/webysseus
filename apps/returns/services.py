from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.orders.models import Order
from .models import Refund, ReturnItem, ReturnRequest


from apps.notifications.services import notify_customer
from apps.notifications.models import Notification

ACTIVE_RETURN_STATUSES = [
    ReturnRequest.Status.PENDING,
    ReturnRequest.Status.APPROVED,
    ReturnRequest.Status.RECEIVED,
]


@transaction.atomic
def create_return_request(
    *,
    customer,
    order,
    reason,
    items,
    request_type=ReturnRequest.RequestType.RETURN,
    customer_notes="",
):
    """
    Create a return request using prices and quantities from the original order.

    items must be a mapping of OrderItem IDs to requested quantities.
    Example: {12: 1, 15: 2}
    """

    order = Order.objects.get(
        pk=order.pk,
        user=customer,
    )

    if order.status not in [
        Order.Status.PAID,
        Order.Status.PROCESSING,
        Order.Status.SHIPPED,
        Order.Status.DELIVERED,
    ]:
        raise ValidationError(
            "برای این سفارش امکان ثبت درخواست مرجوعی وجود ندارد."
        )

    if not reason.strip():
        raise ValidationError("لطفاً دلیل درخواست را وارد کنید.")

    if not items:
        raise ValidationError("حداقل یک محصول باید انتخاب شود.")

    order_items = {
        item.pk: item
        for item in order.items.all()
    }

    return_request = ReturnRequest.objects.create(
        order=order,
        customer=customer,
        request_type=request_type,
        reason=reason.strip(),
        customer_notes=customer_notes.strip(),
    )

    for order_item_id, quantity in items.items():
        order_item = order_items.get(int(order_item_id))

        if order_item is None:
            raise ValidationError("یکی از محصولات انتخاب‌شده معتبر نیست.")

        if quantity < 1:
            raise ValidationError("تعداد مرجوعی باید حداقل یک باشد.")

        previously_requested = 0

        previous_items = ReturnItem.objects.filter(
            order_item=order_item,
            return_request__status__in=ACTIVE_RETURN_STATUSES,
        )

        for previous_item in previous_items:
            previously_requested += previous_item.quantity

        available_quantity = order_item.quantity - previously_requested

        if quantity > available_quantity:
            raise ValidationError(
                f"تعداد قابل درخواست برای {order_item.product_name} "
                f"حداکثر {available_quantity} است."
            )

        ReturnItem.objects.create(
            return_request=return_request,
            order_item=order_item,
            quantity=quantity,
            unit_price_rial=order_item.unit_price_rial,
            line_total_rial=order_item.unit_price_rial * quantity,
        )

    notify_customer(
        user=customer,
        category=Notification.Category.RETURN,
        title="درخواست مرجوعی ثبت شد",
        message=(
            f"درخواست {return_request.request_number} "
            f"برای سفارش {order.order_number} ثبت شد "
            "و در انتظار بررسی است."
        ),
        target_url=f"/returns/{return_request.pk}/",
        idempotency_key=f"return-created-{return_request.pk}",
    )

    return return_request


@transaction.atomic
def review_return_request(
    *,
    return_request,
    decision,
    staff_user,
    staff_notes="",
):
    if return_request.status != ReturnRequest.Status.PENDING:
        raise ValidationError("این درخواست قبلاً بررسی شده است.")

    if decision not in [
        ReturnRequest.Status.APPROVED,
        ReturnRequest.Status.REJECTED,
    ]:
        raise ValidationError("تصمیم انتخاب‌شده معتبر نیست.")

    return_request.status = decision
    return_request.reviewed_by = staff_user
    return_request.reviewed_at = timezone.now()
    return_request.staff_notes = staff_notes
    return_request.save(
        update_fields=[
            "status",
            "reviewed_by",
            "reviewed_at",
            "staff_notes",
            "updated_at",
        ]
    )

    decision_title = (
        "درخواست مرجوعی شما تأیید شد"
        if decision == ReturnRequest.Status.APPROVED
        else "درخواست مرجوعی شما رد شد"
    )

    notify_customer(
        user=return_request.customer,
        category=Notification.Category.RETURN,
        title=decision_title,
        message=(
            f"وضعیت درخواست {return_request.request_number} تغییر کرد.\n"
            f"توضیحات: {staff_notes or 'توضیحات دیگری ثبت نشده است.'}"
        ),
        target_url=f"/returns/{return_request.pk}/",
        idempotency_key=f"return-reviewed-{return_request.pk}",
    )

    return return_request


@transaction.atomic
def mark_return_received(*, return_request, staff_user, staff_notes=""):
    if return_request.status != ReturnRequest.Status.APPROVED:
        raise ValidationError(
            "فقط درخواست‌های تأییدشده را می‌توان دریافت‌شده ثبت کرد."
        )

    return_request.status = ReturnRequest.Status.RECEIVED
    return_request.reviewed_by = staff_user

    if staff_notes:
        return_request.staff_notes = staff_notes

    return_request.save(
        update_fields=[
            "status",
            "reviewed_by",
            "staff_notes",
            "updated_at",
        ]
    )

    notify_customer(
        user=return_request.customer,
        category=Notification.Category.RETURN,
        title="کالای مرجوعی دریافت شد",
        message=(
            f"کالای مربوط به درخواست {return_request.request_number} "
            "دریافت شد و مراحل بعدی در حال انجام است."
        ),
        target_url=f"/returns/{return_request.pk}/",
        idempotency_key=f"return-received-{return_request.pk}",
    )

    return return_request


@transaction.atomic
def create_refund(
    *,
    return_request,
    amount_rial,
    method,
    staff_user,
    staff_notes="",
):
    if return_request.status not in [
        ReturnRequest.Status.APPROVED,
        ReturnRequest.Status.RECEIVED,
    ]:
        raise ValidationError(
            "برای این درخواست امکان ثبت بازپرداخت وجود ندارد."
        )

    if amount_rial <= 0:
        raise ValidationError("مبلغ بازپرداخت باید بیشتر از صفر باشد.")

    maximum_refund = sum(
        item.line_total_rial
        for item in return_request.items.all()
    )

    if amount_rial > maximum_refund:
        raise ValidationError(
            "مبلغ بازپرداخت نمی‌تواند از ارزش محصولات انتخاب‌شده بیشتر باشد."
        )

    if hasattr(return_request, "refund"):
        raise ValidationError("برای این درخواست قبلاً بازپرداخت ثبت شده است.")

    refund = Refund.objects.create(
        return_request=return_request,
        amount_rial=amount_rial,
        method=method,
        processed_by=staff_user,
        staff_notes=staff_notes,
    )

    return refund


@transaction.atomic
def complete_refund(
    *,
    refund,
    staff_user,
    reference_number="",
):
    if refund.status != Refund.Status.PENDING:
        raise ValidationError(
            "فقط بازپرداخت‌های در انتظار را می‌توان تکمیل کرد."
        )

    refund.status = Refund.Status.COMPLETED
    refund.processed_by = staff_user
    refund.reference_number = reference_number
    refund.completed_at = timezone.now()
    refund.save(
        update_fields=[
            "status",
            "processed_by",
            "reference_number",
            "completed_at",
            "updated_at",
        ]
    )

    notify_customer(
        user=return_request.customer,
        category=Notification.Category.REFUND,
        title="بازپرداخت انجام شد",
        message=(
            f"بازپرداخت درخواست {return_request.request_number} "
            f"به مبلغ {refund.amount_rial:,} ریال ثبت و تکمیل شد."
        ),
        target_url=f"/returns/{return_request.pk}/",
        idempotency_key=f"refund-completed-{refund.pk}",
    )

    return_request = refund.return_request
    return_request.status = ReturnRequest.Status.REFUNDED
    return_request.save(update_fields=["status", "updated_at"])

    return refund