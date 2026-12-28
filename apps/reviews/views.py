from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.catalog.models import Product

from .forms import ProductReviewForm
from .models import ProductReview
from .services import refresh_verified_purchase


@login_required
def create_review(request, product_id):
    product = get_object_or_404(
        Product,
        pk=product_id,
        status=Product.Status.PUBLISHED,
    )

    existing = ProductReview.objects.filter(
        product=product,
        user=request.user,
    ).first()

    if existing:
        messages.info(request, "شما قبلاً برای این محصول دیدگاه ثبت کرده‌اید.")
        return redirect("reviews:edit", review_id=existing.pk)

    if request.method == "POST":
        form = ProductReviewForm(request.POST)

        if form.is_valid():
            review = form.save(commit=False)
            review.product = product
            review.user = request.user
            review.status = ProductReview.Status.PENDING

            refresh_verified_purchase(review)
            review.save()

            messages.success(
                request,
                "دیدگاه شما ثبت شد و پس از بررسی نمایش داده می‌شود.",
            )

            return redirect("catalog:product_detail", slug=product.slug)

    else:
        form = ProductReviewForm()

    return render(
        request,
        "reviews/review_form.html",
        {
            "form": form,
            "product": product,
            "page_title": "ثبت دیدگاه",
        },
    )


@login_required
def edit_review(request, review_id):
    review = get_object_or_404(
        ProductReview,
        pk=review_id,
        user=request.user,
    )

    if request.method == "POST":
        form = ProductReviewForm(request.POST, instance=review)

        if form.is_valid():
            updated_review = form.save(commit=False)

            refresh_verified_purchase(updated_review)
            updated_review.status = ProductReview.Status.PENDING
            updated_review.moderated_at = None
            updated_review.save()

            messages.success(
                request,
                "دیدگاه ویرایش شد و دوباره برای بررسی ارسال شد.",
            )

            return redirect("reviews:my_reviews")

    else:
        form = ProductReviewForm(instance=review)

    return render(
        request,
        "reviews/review_form.html",
        {
            "form": form,
            "product": review.product,
            "review": review,
            "page_title": "ویرایش دیدگاه",
        },
    )


@login_required
@require_POST
def delete_review(request, review_id):
    review = get_object_or_404(
        ProductReview,
        pk=review_id,
        user=request.user,
    )

    review.delete()

    messages.success(request, "دیدگاه شما حذف شد.")

    return redirect("reviews:my_reviews")


@login_required
def my_reviews(request):
    queryset = ProductReview.objects.filter(
        user=request.user,
    ).select_related("product")

    paginator = Paginator(queryset, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "reviews/my_reviews.html",
        {"page_obj": page_obj},
    )