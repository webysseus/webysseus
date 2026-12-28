import csv
from datetime import timedelta

from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET

from apps.orders.models import Order
from apps.payments.models import Payment
from apps.returns.models import Refund

from .services import (
    get_dashboard_report,
    get_successful_orders,
)


def staff_required(user):
    return user.is_authenticated and user.is_staff


staff_login_required = user_passes_test(
    staff_required,
    login_url="accounts:phone_login",
)


def get_date_range(request):
    """
    Read a date range from query parameters.

    Default: last 30 days, including today.
    """

    today = timezone.localdate()

    end_value = request.GET.get("end")
    start_value = request.GET.get("start")

    try:
        end_date = (
            timezone.datetime.strptime(end_value, "%Y-%m-%d").date()
            if end_value else today
        )
    except (ValueError, TypeError):
        end_date = today

    try:
        start_date = (
            timezone.datetime.strptime(start_value, "%Y-%m-%d").date()
            if start_value else end_date - timedelta(days=29)
        )
    except (ValueError, TypeError):
        start_date = end_date - timedelta(days=29)

    if start_date > end_date:
        start_date = end_date - timedelta(days=29)

    # Prevent accidentally requesting an enormous report.
    if (end_date - start_date).days > 365:
        start_date = end_date - timedelta(days=365)

    return start_date, end_date


@staff_login_required
@require_GET
def dashboard(request):
    start_date, end_date = get_date_range(request)

    report = get_dashboard_report(start_date, end_date)

    daily_sales = report["daily_sales"]
    maximum_revenue = max(
        (item["revenue"] for item in daily_sales),
        default=0,
    )

    for item in daily_sales:
        item["bar_height"] = (
            round(item["revenue"] / maximum_revenue * 100)
            if maximum_revenue
            else 0
        )

    context = {
        **report,
        "start_date": start_date,
        "end_date": end_date,
    }

    return render(
        request,
        "analytics/dashboard.html",
        context,
    )


@staff_login_required
@require_GET
def sales_csv(request):
    start_date, end_date = get_date_range(request)

    orders = (
        get_successful_orders(start_date, end_date)
        .select_related("user")
        .order_by("-created_at")
    )

    response = HttpResponse(
        content_type="text/csv; charset=utf-8",
    )
    response["Content-Disposition"] = (
        f'attachment; filename="webysseus-sales-{start_date}-{end_date}.csv"'
    )

    # Excel-compatible UTF-8 BOM.
    response.write("\ufeff")

    writer = csv.writer(response)

    writer.writerow([
        "Order Number",
        "Date",
        "Customer",
        "Status",
        "Subtotal Rial",
        "Discount Rial",
        "Shipping Rial",
        "Total Rial",
    ])

    for order in orders.iterator():
        writer.writerow([
            order.order_number,
            timezone.localtime(order.created_at).strftime("%Y-%m-%d %H:%M"),
            str(order.user),
            order.get_status_display(),
            order.subtotal_rial,
            order.discount_rial,
            order.shipping_cost_rial,
            order.total_rial,
        ])

    return response


@staff_login_required
@require_GET
def refunds_csv(request):
    start_date, end_date = get_date_range(request)

    refunds = (
        Refund.objects
        .filter(
            status=Refund.Status.COMPLETED,
            completed_at__date__gte=start_date,
            completed_at__date__lte=end_date,
        )
        .select_related(
            "return_request",
            "return_request__order",
            "return_request__customer",
        )
        .order_by("-completed_at")
    )

    response = HttpResponse(
        content_type="text/csv; charset=utf-8",
    )
    response["Content-Disposition"] = (
        f'attachment; filename="webysseus-refunds-{start_date}-{end_date}.csv"'
    )

    response.write("\ufeff")

    writer = csv.writer(response)

    writer.writerow([
        "Return Request",
        "Order Number",
        "Customer",
        "Amount Rial",
        "Method",
        "Reference",
        "Completed At",
    ])

    for refund in refunds.iterator():
        writer.writerow([
            refund.return_request.request_number,
            refund.return_request.order.order_number,
            str(refund.return_request.customer),
            refund.amount_rial,
            refund.get_method_display(),
            refund.reference_number,
            (
                timezone.localtime(refund.completed_at).strftime(
                    "%Y-%m-%d %H:%M"
                )
                if refund.completed_at
                else ""
            ),
        ])

    return response