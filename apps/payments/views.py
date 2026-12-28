from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from apps.orders.models import Order

from .gateways.registry import get_gateway
from .models import Payment
from .services import (
    finalize_verified_payment,
    start_order_payment,
)


@login_required
@require_POST
def start_payment(request, order_number):
    order = get_object_or_404(
        Order,
        order_number=order_number,
        user=request.user,
    )

    callback_url = request.build_absolute_uri(
        reverse("payments:zarinpal_callback")
    )

    try:
        payment, redirect_url = start_order_payment(
            order=order,
            user=request.user,
            callback_url=callback_url,
        )
    except (ValidationError, ValueError) as exc:
        error_message = (
            " ".join(exc.messages)
            if isinstance(exc, ValidationError)
            else str(exc)
        )
        messages.error(request, error_message)
        return redirect(
            "orders:detail",
            order_number=order.order_number,
        )

    return redirect(redirect_url)


@csrf_exempt
@require_GET
def zarinpal_callback(request):
    """
    Gateway callback.

    The callback parameters are untrusted. Only server-side verification
    can confirm that a payment succeeded.
    """

    authority = request.GET.get("Authority", "").strip()
    status = request.GET.get("Status", "").strip().upper()

    if not authority:
        return HttpResponse("شناسه پرداخت ارسال نشده است.", status=400)

    payment = get_object_or_404(
        Payment.objects.select_related("order"),
        provider=Payment.Provider.ZARINPAL,
        authority=authority,
    )

    if payment.status == Payment.Status.SUCCEEDED:
        return redirect(
            "payments:result",
            payment_id=payment.pk,
        )

    if status != "OK":
        if payment.status == Payment.Status.PENDING:
            payment.status = Payment.Status.CANCELLED
            payment.failure_code = "customer_cancelled"
            payment.failure_message = "پرداخت توسط مشتری لغو شد."
            payment.save(
                update_fields=[
                    "status",
                    "failure_code",
                    "failure_message",
                    "updated_at",
                ]
            )

        return redirect(
            "payments:result",
            payment_id=payment.pk,
        )

    gateway = get_gateway(Payment.Provider.ZARINPAL)

    verification = gateway.verify_payment(
        authority=payment.authority,
        amount_rial=payment.amount_rial,
    )

    if not verification.success:
        if payment.status == Payment.Status.PENDING:
            payment.status = Payment.Status.FAILED
            payment.failure_code = verification.error_code
            payment.failure_message = verification.error_message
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

        return redirect(
            "payments:result",
            payment_id=payment.pk,
        )

    result = finalize_verified_payment(
        payment=payment,
        verification=verification,
    )

    if result == "paid":
        messages.success(request, "پرداخت با موفقیت تأیید شد.")
    elif result == "already_paid":
        messages.info(request, "این پرداخت قبلاً تأیید شده است.")
    elif result == "needs_review":
        messages.warning(
            request,
            "پرداخت تأیید شده اما نیازمند بررسی پشتیبانی است.",
        )

    return redirect(
        "payments:result",
        payment_id=payment.pk,
    )


@login_required
def payment_result(request, payment_id):
    payment = get_object_or_404(
        Payment.objects.select_related("order"),
        pk=payment_id,
        order__user=request.user,
    )

    return render(
        request,
        "payments/payment_result.html",
        {"payment": payment},
    )