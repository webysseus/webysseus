from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import Category, Product


class ProductStorefrontTests(TestCase):
    """Tests for public product listing, filtering and details."""

    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(
            name="Electronics",
            slug="electronics",
            is_active=True,
        )

        cls.second_category = Category.objects.create(
            name="Fashion",
            slug="fashion",
            is_active=True,
        )

        cls.published_product = Product.objects.create(
            name="Test Smartphone",
            slug="test-smartphone",
            sku="TEST-PHONE-001",
            status=Product.Status.PUBLISHED,
            price_rial=10000000,
            short_description="A test smartphone",
            description="Detailed smartphone description",
        )

        cls.published_product.categories.add(cls.category)

        cls.second_product = Product.objects.create(
            name="Test Laptop",
            slug="test-laptop",
            sku="TEST-LAPTOP-001",
            status=Product.Status.PUBLISHED,
            price_rial=20000000,
        )

        cls.second_product.categories.add(cls.category)

        cls.draft_product = Product.objects.create(
            name="Hidden Draft Product",
            slug="hidden-draft-product",
            status=Product.Status.DRAFT,
            price_rial=5000000,
        )

        cls.draft_product.categories.add(cls.category)

    def test_product_list_page_loads(self):
        response = self.client.get(
            reverse("catalog:product_list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Smartphone")
        self.assertContains(response, "Test Laptop")

    def test_draft_products_are_not_public(self):
        response = self.client.get(
            reverse("catalog:product_list")
        )

        self.assertNotContains(response, "Hidden Draft Product")

    def test_product_search(self):
        response = self.client.get(
            reverse("catalog:product_list"),
            {"q": "Smartphone"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Smartphone")
        self.assertNotContains(response, "Test Laptop")

    def test_category_filter(self):
        response = self.client.get(
            reverse("catalog:product_list"),
            {"category": self.category.slug},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Smartphone")
        self.assertContains(response, "Test Laptop")

    def test_invalid_category_does_not_show_unrelated_products(self):
        response = self.client.get(
            reverse("catalog:product_list"),
            {"category": "does-not-exist"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Test Smartphone")
        self.assertNotContains(response, "Test Laptop")

    def test_price_filter(self):
        response = self.client.get(
            reverse("catalog:product_list"),
            {
                "min_price": "15000000",
                "max_price": "25000000",
            },
        )

        self.assertContains(response, "Test Laptop")
        self.assertNotContains(response, "Test Smartphone")

    def test_price_sorting(self):
        response = self.client.get(
            reverse("catalog:product_list"),
            {"sort": "price_asc"},
        )

        products = list(response.context["products"])

        self.assertEqual(
            products[0],
            self.published_product,
        )

    def test_product_detail_page_loads(self):
        response = self.client.get(
            reverse(
                "catalog:product_detail",
                kwargs={"slug": self.published_product.slug},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Smartphone")
        self.assertContains(response, "TEST-PHONE-001")
        self.assertContains(response, "۱۰٬۰۰۰٬۰۰۰")

    def test_draft_product_detail_returns_404(self):
        response = self.client.get(
            reverse(
                "catalog:product_detail",
                kwargs={"slug": self.draft_product.slug},
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_category_detail_displays_published_products(self):
        response = self.client.get(
            self.category.get_absolute_url()
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Smartphone")
        self.assertContains(response, "Test Laptop")
        self.assertNotContains(response, "Hidden Draft Product")

    def test_product_pagination(self):
        for number in range(13):
            product = Product.objects.create(
                name=f"Pagination Product {number}",
                slug=f"pagination-product-{number}",
                status=Product.Status.PUBLISHED,
                price_rial=1000000 + number,
            )

            product.categories.add(self.second_category)

        response = self.client.get(
            reverse("catalog:product_list"),
            {"category": self.second_category.slug},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 1)
        self.assertEqual(len(response.context["products"]), 12)

        second_page = self.client.get(
            reverse("catalog:product_list"),
            {
                "category": self.second_category.slug,
                "page": "2",
            },
        )

        self.assertEqual(second_page.status_code, 200)
        self.assertEqual(second_page.context["page_obj"].number, 2)
        self.assertEqual(len(second_page.context["products"]), 1)