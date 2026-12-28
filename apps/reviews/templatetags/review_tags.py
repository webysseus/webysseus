from django import template
from django.core.paginator import Paginator
from django.db.models import Avg, Count

from apps.reviews.models import ProductReview


register = template.Library()


@register.inclusion_tag(
    "reviews/partials/product_reviews.html",
    takes_context=True,
)
def product_reviews(context, product):
    request = context["request"]

    approved = ProductReview.objects.filter(
        product=product,
        status=ProductReview.Status.APPROVED,
    ).select_related("user")

    summary = approved.aggregate(
        average=Avg("rating"),
        total=Count("id"),
    )

    distribution = {}

    for rating in range(5, 0, -1):
        count = approved.filter(rating=rating).count()

        distribution[rating] = {
            "count": count,
            "percentage": (
                round(count * 100 / summary["total"])
                if summary["total"]
                else 0
            ),
        }

    paginator = Paginator(approved, 8)
    page_obj = paginator.get_page(request.GET.get("reviews_page"))

    own_review = None

    if request.user.is_authenticated:
        own_review = ProductReview.objects.filter(
            product=product,
            user=request.user,
        ).first()

    return {
        "request": request,
        "product": product,
        "page_obj": page_obj,
        "average_rating": summary["average"] or 0,
        "total_reviews": summary["total"],
        "distribution": distribution,
        "own_review": own_review,
    }