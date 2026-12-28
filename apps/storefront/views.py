
from django.db.models import Prefetch, Q
from django.shortcuts import render
from django.utils import timezone

from apps.catalog.models import Category, Product, ProductImage
from .models import HomepageBanner, HomepageHero, HomepageSection


def home(request):
    """Render the public storefront homepage."""

    query = request.GET.get("q", "").strip()[:100]

    categories = (
        Category.objects
        .filter(parent__isnull=True, is_active=True)
        .order_by("sort_order", "name")[:8]
    )

    published_products = (
        Product.objects
        .filter(status=Product.Status.PUBLISHED)
        .select_related("primary_category")
        .prefetch_related(
            "categories",
            Prefetch(
                "images",
                queryset=ProductImage.objects.order_by(
                    "-is_primary",
                    "sort_order",
                    "id",
                ),
            ),
        )
    )

    if query:
        products = (
            published_products
            .filter(
                Q(name__icontains=query)
                | Q(short_description__icontains=query)
                | Q(description__icontains=query)
                | Q(sku__icontains=query)
            )
            .order_by("-is_featured", "-created_at")[:12]
        )
        section_title = "نتایج جستجو"
    else:
        products = (
            published_products
            .filter(is_featured=True)
            .order_by("-created_at")[:8]
        )
        if not products.exists():
            products = published_products.order_by("-created_at")[:8]
        section_title = "محصولات منتخب"

    now = timezone.now()

    banners = (
        HomepageBanner.objects
        .filter(is_active=True)
        .filter(Q(starts_at__isnull=True) | Q(starts_at__lte=now))
        .filter(Q(ends_at__isnull=True) | Q(ends_at__gt=now))
        .order_by("sort_order", "-created_at")
    )

    hero = HomepageHero.objects.filter(pk=1, is_active=True).first()

    homepage_sections = []

    if not query:
        sections = HomepageSection.objects.filter(
            is_enabled=True,
        ).order_by("sort_order", "id")

        for section in sections:
            if section.section_type == HomepageSection.SectionType.CATEGORIES:
                items = (
                    Category.objects
                    .filter(parent__isnull=True, is_active=True)
                    .order_by("sort_order", "name")[:section.item_limit]
                )

            elif section.section_type == HomepageSection.SectionType.NEW_ARRIVALS:
                items = (
                    published_products
                    .order_by("-created_at")[:section.item_limit]
                )

            else:
                items = (
                    published_products
                    .filter(is_featured=True)
                    .order_by("-created_at")[:section.item_limit]
                )

            homepage_sections.append({
                "section": section,
                "items": items,
            })

    context = {
        "categories": categories,
        "products": products,
        "search_query": query,
        "section_title": section_title,
        "is_search": bool(query),
        "hero": hero,
        "homepage_banners": banners,
        "homepage_sections": homepage_sections,
    }

    return render(request, "storefront/home.html", context)
