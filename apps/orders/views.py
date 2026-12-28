from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from apps.accounts.models import CustomerAddress
from apps.cart.services import get_cart_summary
from apps.orders.forms import CheckoutForm
from apps.orders.models import Order
from apps.orders.services import create_order
from apps.promotions.services import validate_coupon


COUPON_SESSION_KEY = "webysseus_checkout_coupon"


@login_required
@require_http_methods(["GET", "POST"])
def checkout(request):

    addresses_exist = CustomerAddress.objects.filter(
        user=request.user
    ).exists()

    if not addresses_exist:
        messages.info(
            request,
            "برای ثبت سفارش ابتدا باید یک نشانی تحویل ثبت کنید.",
        )
        return redirect("accounts:address_create")

    # -------------------------------------------------
    # COUPON APPLICATION / REMOVAL
    # -------------------------------------------------

    if request.method == "POST":
        action = request.POST.get("action", "create_order")

        if action == "apply_coupon":
            code = request.POST.get("coupon_code", "").strip()

            cart_summary = get_cart_summary(request)

            try:
                coupon, discount = validate_coupon(
                    code=code,
                    user=request.user,
                    subtotal_rial=cart_summary["cart_subtotal_rial"],
                )

            except ValidationError as error:
                messages.error(request, " ".join(error.messages))

            else:
                request.session[COUPON_SESSION_KEY] = coupon.code
                messages.success(
                    request,
                    f"کد تخفیف {coupon.code} با موفقیت اعمال شد.",
                )

            return redirect("orders:checkout")

        if action == "remove_coupon":
            request.session.pop(COUPON_SESSION_KEY, None)

            messages.success(
                request,
                "کد تخفیف از سفارش حذف شد.",
            )

            return redirect("orders:checkout")

    # -------------------------------------------------
    # CHECKOUT FORM
    # -------------------------------------------------

    if request.method == "POST":
        form = CheckoutForm(request.POST, user=request.user)

        if form.is_valid():
            try:
                order = create_order(
                    user=request.user,
                    address=form.cleaned_data["address"],
                    customer_notes=form.cleaned_data["customer_notes"],
                    shipping_rate_id=form.cleaned_data["shipping_rate"],
                    coupon_code=request.session.get(COUPON_SESSION_KEY),
                )

            except (
                ValidationError,
                CustomerAddress.DoesNotExist,
            ) as error:

                if isinstance(error, ValidationError):
                    messages.error(request, " ".join(error.messages))
                else:
                    messages.error(
                        request,
                        "نشانی انتخاب‌شده معتبر نیست. دوباره انتخاب کنید.",
                    )

            else:
                request.session.pop(COUPON_SESSION_KEY, None)

                messages.success(
                    request,
                    "سفارش شما با موفقیت ثبت شد.",
                )

                return redirect(
                    "orders:detail",
                    order_number=order.order_number,
                )

    else:
        form = CheckoutForm(
            user=request.user,
            initial={
                "address": request.GET.get("address")
            } if request.GET.get("address") else {},
        )

    # -------------------------------------------------
    # CHECKOUT SUMMARY AND COUPON PREVIEW
    # -------------------------------------------------

    cart_summary = get_cart_summary(request)

    coupon = None
    discount = 0
    coupon_code = request.session.get(COUPON_SESSION_KEY)

    if coupon_code:
        try:
            coupon, discount = validate_coupon(
                code=coupon_code,
                user=request.user,
                subtotal_rial=cart_summary["cart_subtotal_rial"],
            )

        except ValidationError as error:
            request.session.pop(COUPON_SESSION_KEY, None)

            messages.warning(
                request,
                "کد تخفیف دیگر قابل استفاده نیست: "
                + " ".join(error.messages),
            )

    context = {
        "form": form,
        "cart_rows": cart_summary["cart_rows"],
        "cart_count": cart_summary["cart_count"],
        "cart_subtotal_rial": cart_summary["cart_subtotal_rial"],
        "applied_coupon": coupon,
        "coupon_discount_rial": discount,
        "checkout_total_before_shipping": (
            cart_summary["cart_subtotal_rial"] - discount
        ),
    }

    return render(
        request,
        "orders/checkout.html",
        context,
    )


@login_required
def order_list(request):
    orders = Order.objects.filter(
        user=request.user,
    ).prefetch_related("items")

    return render(
        request,
        "orders/order_list.html",
        {"orders": orders},
    )


@login_required
def order_detail(request, order_number):
    order = get_object_or_404(
        Order.objects.prefetch_related("items"),
        order_number=order_number,
        user=request.user,
    )

    return render(
        request,
        "orders/order_detail.html",
        {"order": order},
    )