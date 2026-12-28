from django.core.paginator import Paginator
from django.db.models import F, Prefetch
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render

from apps.catalog.models import (
    Category,
    Product,
    ProductAttributeValue,
    ProductImage,
    ProductVariant,
)
from apps.catalog.search import (
    get_product_suggestions,
    normalize_search_text,
    search_products,
)
from apps.catalog.services import get_effective_category_attributes

from apps.cart.services import get_available_quantity


PRODUCTS_PER_PAGE = 12


def published_products():
    """Return published products with their common related objects."""

    return (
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


def apply_product_filters(request, queryset):
    """Apply normalized search, category, price, discount and sorting."""

    query = normalize_search_text(
        request.GET.get("q", "")[:100]
    )

    category_slug = request.GET.get("category", "").strip()
    min_price = request.GET.get("min_price", "").strip()
    max_price = request.GET.get("max_price", "").strip()
    sort = request.GET.get(
    "sort",
    "relevance" if query else "newest",
    ).strip()
    discount_only = request.GET.get("discount", "") == "1"

    if query:
        queryset = search_products(queryset, query)

    selected_category = None

    if category_slug:
        selected_category = Category.objects.filter(
            slug=category_slug,
            is_active=True,
        ).first()

        if selected_category:
            queryset = queryset.filter(
                categories=selected_category,
            )
        else:
            queryset = queryset.none()

    if min_price.isdigit():
        queryset = queryset.filter(
            price_rial__gte=int(min_price),
        )

    if max_price.isdigit():
        queryset = queryset.filter(
            price_rial__lte=int(max_price),
        )

    if discount_only:
        queryset = queryset.filter(
            compare_at_price_rial__gt=F("price_rial"),
        )

    sorting_options = {
        "newest": ("-created_at", "-id"),
        "price_asc": ("price_rial", "id"),
        "price_desc": ("-price_rial", "-id"),
        "name": ("name", "id"),
    }

    if sort == "relevance" and query:
        queryset = queryset.order_by(
            "-search_relevance",
            "-created_at",
        )
    else:
        if sort not in sorting_options:
            sort = "newest"

        queryset = queryset.order_by(*sorting_options[sort])

    queryset = queryset.distinct()

    return queryset, {
        "search_query": query,
        "selected_category": selected_category,
        "selected_category_slug": category_slug,
        "min_price": min_price,
        "max_price": max_price,
        "sort": sort,
        "discount_only": discount_only,
    }


def paginate_products(request, queryset):
    """Paginate products while preserving active query parameters."""

    paginator = Paginator(queryset, PRODUCTS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get("page"))

    query_parameters = request.GET.copy()
    query_parameters.pop("page", None)

    return page_obj, query_parameters.urlencode()


def category_list(request):
    """Display active top-level categories."""

    categories = (
        Category.objects
        .filter(
            parent__isnull=True,
            is_active=True,
        )
        .prefetch_related("children")
        .order_by("sort_order", "name")
    )

    return render(
        request,
        "catalog/category_list.html",
        {"categories": categories},
    )


def category_detail(request, slug):
    """Display a category, its subcategories, attributes and products."""

    category = get_object_or_404(
        Category,
        slug=slug,
        is_active=True,
    )

    subcategories = (
        Category.objects
        .filter(
            parent=category,
            is_active=True,
        )
        .order_by("sort_order", "name")
    )

    attributes = get_effective_category_attributes(category)

    products = published_products().filter(
        categories=category,
    )

    products, filter_context = apply_product_filters(
        request,
        products,
    )

    page_obj, query_string = paginate_products(
        request,
        products,
    )

    context = {
        "category": category,
        "subcategories": subcategories,
        "attributes": attributes,
        "products": page_obj.object_list,
        "page_obj": page_obj,
        "query_string": query_string,
        **filter_context,
    }

    return render(
        request,
        "catalog/category_detail.html",
        context,
    )


def product_list(request):
    """Display published products with search and filtering."""

    products, filter_context = apply_product_filters(
        request,
        published_products(),
    )

    page_obj, query_string = paginate_products(
        request,
        products,
    )

    categories = (
        Category.objects
        .filter(is_active=True)
        .order_by("sort_order", "name")
    )

    context = {
        "products": page_obj.object_list,
        "page_obj": page_obj,
        "query_string": query_string,
        "categories": categories,
        **filter_context,
    }

    return render(
        request,
        "catalog/product_list.html",
        context,
    )


def product_suggestions(request):
    """Return product suggestions as JSON for the header search."""

    query = request.GET.get("q", "")

    suggestions = get_product_suggestions(query)

    return JsonResponse({
        "results": suggestions,
    })


def product_detail(request, slug):
    """Display a published product, images, variants and stock."""

    product = get_object_or_404(
        published_products().prefetch_related(
            Prefetch(
                "variants",
                queryset=ProductVariant.objects.filter(
                    is_active=True,
                ).order_by("sort_order", "id"),
            ),
            Prefetch(
                "attribute_values",
                queryset=ProductAttributeValue.objects.filter(
                    attribute__is_active=True,
                ).select_related("attribute"),
            ),
        ),
        slug=slug,
    )

    variants = list(product.variants.all())

    for variant in variants:
        variant.available_quantity = get_available_quantity(
            product,
            variant,
        )

    product_available_quantity = get_available_quantity(product)

    return render(
        request,
        "catalog/product_detail.html",
        {
            "product": product,
            "images": product.images.all(),
            "variants": variants,
            "attribute_values": product.attribute_values.all(),
            "product_available_quantity": product_available_quantity,
        },
    )