from datetime import timedelta

from django.db.models import (
    Count,
    Exists,
    F,
    OuterRef,
    Q,
    Sum,
    Value,
)
from django.db.models.functions import Coalesce, TruncDate
from django.utils import timezone

from apps.orders.models import Order, OrderItem
from apps.payments.models import Payment
from apps.returns.models import Refund


SUCCESSFUL_ORDER_STATUSES = [
    Order.Status.PAID,
    Order.Status.PROCESSING,
    Order.Status.SHIPPED,
    Order.Status.DELIVERED,
]


def get_successful_orders(start_date, end_date):
    """
    Return successful orders within an inclusive date range.

    A successful payment record is required in addition to a successful
    order status. Exists avoids duplicate orders if multiple payments
    were attempted for the same order.
    """

    successful_payment = Payment.objects.filter(
        order_id=OuterRef("pk"),
        status=Payment.Status.SUCCEEDED,
    )

    return (
        Order.objects
        .filter(
            status__in=SUCCESSFUL_ORDER_STATUSES,
            created_at__date__gte=start_date,
            created_at__date__lte=end_date,
        )
        .annotate(
            has_successful_payment=Exists(successful_payment)
        )
        .filter(has_successful_payment=True)
    )


def get_completed_refunds(start_date, end_date):
    return Refund.objects.filter(
        status=Refund.Status.COMPLETED,
        completed_at__date__gte=start_date,
        completed_at__date__lte=end_date,
    )


def get_sales_report(start_date, end_date):
    """
    Calculate the store's sales KPIs for the selected period.

    Sales exclude shipping charges. Discounts are already reflected
    in the stored order total and are reported separately.
    """

    orders = get_successful_orders(start_date, end_date)
    refunds = get_completed_refunds(start_date, end_date)

    order_totals = orders.aggregate(
        order_count=Count("id"),
        merchandise_subtotal=Coalesce(
            Sum("subtotal_rial"),
            Value(0),
        ),
        shipping_total=Coalesce(
            Sum("shipping_cost_rial"),
            Value(0),
        ),
        discount_total=Coalesce(
            Sum("discount_rial"),
            Value(0),
        ),
        collected_total=Coalesce(
            Sum("total_rial"),
            Value(0),
        ),
    )

    refund_totals = refunds.aggregate(
        refund_count=Count("id"),
        refund_total=Coalesce(
            Sum("amount_rial"),
            Value(0),
        ),
    )

    collected_sales = order_totals["collected_total"]
    completed_refunds = refund_totals["refund_total"]

    return {
        "order_count": order_totals["order_count"],
        "merchandise_subtotal": order_totals["merchandise_subtotal"],
        "shipping_total": order_totals["shipping_total"],
        "discount_total": order_totals["discount_total"],
        "collected_total": collected_sales,
        "refund_count": refund_totals["refund_count"],
        "refund_total": completed_refunds,
        "net_revenue": collected_sales - completed_refunds,
        "average_order_value": (
            collected_sales // order_totals["order_count"]
            if order_totals["order_count"]
            else 0
        ),
    }


def get_daily_sales(start_date, end_date):
    """Return one sales entry per calendar day."""

    orders = get_successful_orders(start_date, end_date)

    rows = (
        orders
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(
            order_count=Count("id"),
            revenue=Coalesce(Sum("total_rial"), Value(0)),
        )
        .order_by("day")
    )

    values_by_day = {
        row["day"]: row
        for row in rows
    }

    result = []
    current = start_date

    while current <= end_date:
        row = values_by_day.get(current, {})

        result.append({
            "date": current,
            "order_count": row.get("order_count", 0),
            "revenue": row.get("revenue", 0),
        })

        current += timedelta(days=1)

    return result


def get_top_products(start_date, end_date, limit=10):
    """Rank products by sold quantity and merchandise revenue."""

    orders = get_successful_orders(start_date, end_date)

    return (
        OrderItem.objects
        .filter(order__in=orders)
        .values("product_name", "product_sku")
        .annotate(
            quantity_sold=Coalesce(Sum("quantity"), Value(0)),
            revenue=Coalesce(Sum("line_total_rial"), Value(0)),
        )
        .order_by("-quantity_sold", "-revenue")[:limit]
    )


def get_order_status_report(start_date, end_date):
    return (
        Order.objects
        .filter(
            created_at__date__gte=start_date,
            created_at__date__lte=end_date,
        )
        .values("status")
        .annotate(count=Count("id"))
        .order_by("status")
    )


def get_customer_report(start_date, end_date):
    """
    Count customers who placed successful orders in the period
    and identify customers with more than one such order.
    """

    orders = get_successful_orders(start_date, end_date)

    customers = (
        orders
        .values("user_id")
        .annotate(order_count=Count("id"))
    )

    customer_count = customers.count()
    repeat_customer_count = customers.filter(order_count__gt=1).count()

    return {
        "customer_count": customer_count,
        "repeat_customer_count": repeat_customer_count,
    }


def get_dashboard_report(start_date, end_date):
    """Assemble all analytics for the dashboard."""

    return {
        "sales": get_sales_report(start_date, end_date),
        "daily_sales": get_daily_sales(start_date, end_date),
        "top_products": get_top_products(start_date, end_date),
        "order_statuses": get_order_status_report(start_date, end_date),
        "customers": get_customer_report(start_date, end_date),
    }