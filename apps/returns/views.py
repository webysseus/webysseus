from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render

from apps.orders.models import Order
from .forms import ReturnRequestForm
from .models import ReturnRequest
from .services import create_return_request


@login_required
def return_request_create(request, order_number):
    order = get_object_or_404(
        Order,
        order_number=order_number,
        user=request.user,
    )

    if request.method == "POST":
        form = ReturnRequestForm(
            request.POST,
            order=order,
        )

        if form.is_valid():
            try:
                return_request = create_return_request(
                    customer=request.user,
                    order=order,
                    reason=form.cleaned_data["reason"],
                    customer_notes=form.cleaned_data["customer_notes"],
                    request_type=form.cleaned_data["request_type"],
                    items=form.get_selected_items(),
                )

                messages.success(
                    request,
                    "درخواست شما با موفقیت ثبت شد.",
                )

                return redirect(
                    "returns:detail",
                    request_number=return_request.request_number,
                )

            except ValidationError as exc:
                form.add_error(None, exc)

    else:
        form = ReturnRequestForm(order=order)

    return render(
        request,
        "returns/request_form.html",
        {
            "order": order,
            "form": form,
        },
    )


@login_required
def return_request_list(request):
    return_requests = (
        ReturnRequest.objects
        .filter(customer=request.user)
        .select_related("order")
        .prefetch_related("items")
    )

    return render(
        request,
        "returns/request_list.html",
        {"return_requests": return_requests},
    )


@login_required
def return_request_detail(request, request_number):
    return_request = get_object_or_404(
        ReturnRequest.objects
        .filter(customer=request.user)
        .select_related("order", "refund")
        .prefetch_related("items"),
        request_number=request_number,
    )

    return render(
        request,
        "returns/request_detail.html",
        {"return_request": return_request},
    )