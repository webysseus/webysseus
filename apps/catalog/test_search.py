from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import Category, Product
from apps.catalog.search import normalize_search_text, search_products


class SearchNormalizationTests(TestCase):
    def test_persian_and_arabic_characters_are_normalized(self):
        self.assertEqual(
            normalize_search_text("كیف يک"),
            "کیف یک",
        )

    def test_persian_and_arabic_digits_are_normalized(self):
        self.assertEqual(
            normalize_search_text("۱۲۳ ٤٥٦"),
            "123 456",
        )

    def test_extra_whitespace_is_removed(self):
        self.assertEqual(
            normalize_search_text("  گوشی   سامسونگ  "),
            "گوشی سامسونگ",
        )


class ProductSearchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(
            name="موبایل",
            slug="mobile",
            is_active=True,
        )

        cls.product = Product.objects.create(
            name="گوشی سامسونگ",
            slug="samsung-phone",
            sku="TEST-SAMSUNG",
            status=Product.Status.PUBLISHED,
            price_rial=100000000,
        )

        cls.product.categories.add(cls.category)

        cls.other_product = Product.objects.create(
            name="کیف چرمی",
            slug="leather-bag",
            sku="TEST-BAG",
            status=Product.Status.PUBLISHED,
            price_rial=20000000,
        )

    def test_search_matches_persian_name(self):
        queryset = search_products(
            Product.objects.filter(
                status=Product.Status.PUBLISHED
            ),
            "گوشی",
        )

        self.assertIn(self.product, queryset)
        self.assertNotIn(self.other_product, queryset)

    def test_search_matches_category_name(self):
        queryset = search_products(
            Product.objects.filter(
                status=Product.Status.PUBLISHED
            ),
            "موبایل",
        )

        self.assertIn(self.product, queryset)

    def test_search_requires_all_words(self):
        queryset = search_products(
            Product.objects.filter(
                status=Product.Status.PUBLISHED
            ),
            "گوشی سامسونگ",
        )

        self.assertIn(self.product, queryset)
        self.assertNotIn(self.other_product, queryset)

    def test_suggestions_endpoint_returns_json(self):
        response = self.client.get(
            reverse("catalog:product_suggestions"),
            {"q": "گوشی"},
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(len(data["results"]), 1)
        self.assertEqual(
            data["results"][0]["name"],
            self.product.name,
        )

    def test_suggestions_require_at_least_two_characters(self):
        response = self.client.get(
            reverse("catalog:product_suggestions"),
            {"q": "گ"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["results"], [])