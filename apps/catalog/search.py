import re

from django.db.models import Case, IntegerField, Q, Value, When
from django.urls import reverse

from apps.catalog.models import Product


PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩"
ENGLISH_DIGITS = "0123456789"

DIGIT_TRANSLATION = str.maketrans(
    PERSIAN_DIGITS + ARABIC_DIGITS,
    ENGLISH_DIGITS + ENGLISH_DIGITS,
)


def normalize_search_text(value):
    """Normalize Persian/Arabic characters, digits and whitespace."""

    value = str(value or "").strip().lower()
    value = value.translate(DIGIT_TRANSLATION)

    value = value.replace("ي", "ی")
    value = value.replace("ك", "ک")
    value = value.replace("ۀ", "ه")
    value = value.replace("ة", "ه")

    return re.sub(r"\s+", " ", value)


def search_products(queryset, query):
    """Require every search word to match at least one product field."""

    normalized_query = normalize_search_text(query)

    if not normalized_query:
        return queryset

    terms = normalized_query.split()[:8]

    for term in terms:
        queryset = queryset.filter(
            Q(name__icontains=term)
            | Q(short_description__icontains=term)
            | Q(description__icontains=term)
            | Q(sku__icontains=term)
            | Q(barcode__icontains=term)
            | Q(categories__name__icontains=term)
        )

    first_term = terms[0]

    return queryset.annotate(
        search_relevance=Case(
            When(name__iexact=first_term, then=Value(100)),
            When(name__istartswith=first_term, then=Value(80)),
            When(name__icontains=first_term, then=Value(60)),
            When(sku__iexact=first_term, then=Value(50)),
            default=Value(10),
            output_field=IntegerField(),
        )
    ).distinct()


def get_product_suggestions(query, limit=6):
    """Return published product suggestions for header autocomplete."""

    normalized_query = normalize_search_text(query)

    if len(normalized_query) < 2:
        return []

    products = search_products(
        Product.objects.filter(status=Product.Status.PUBLISHED),
        normalized_query,
    ).order_by(
        "-search_relevance",
        "-created_at",
    )[:limit]

    return [
        {
            "name": product.name,
            "url": reverse(
                "catalog:product_detail",
                kwargs={"slug": product.slug},
            ),
            "price_rial": product.price_rial,
        }
        for product in products
    ]