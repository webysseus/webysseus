from django.test import TestCase
from django.urls import reverse
from django.template import Context, Template

from apps.catalog.models import Category, Product


class StorefrontHomeTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(
            name="الکترونیک",
            slug="electronics",
            is_active=True,
        )

        self.published_product = Product.objects.create(
            name="محصول منتشرشده",
            slug="published-product",
            status=Product.Status.PUBLISHED,
            price_rial=1500000,
            is_featured=True,
        )

        self.published_product.categories.add(self.category)

        self.draft_product = Product.objects.create(
            name="محصول پیش‌نویس",
            slug="draft-product",
            status=Product.Status.DRAFT,
            price_rial=2000000,
        )

    def test_homepage_returns_success(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)

    def test_homepage_uses_correct_template(self):
        response = self.client.get(reverse("home"))

        self.assertTemplateUsed(
            response,
            "storefront/home.html",
        )

    def test_homepage_displays_active_category(self):
        response = self.client.get(reverse("home"))

        self.assertContains(response, "الکترونیک")

    def test_homepage_displays_published_featured_product(self):
        response = self.client.get(reverse("home"))

        self.assertContains(response, "محصول منتشرشده")

    def test_homepage_does_not_display_draft_products(self):
        response = self.client.get(reverse("home"))

        self.assertNotContains(response, "محصول پیش‌نویس")

    def test_homepage_search_finds_published_product(self):
        response = self.client.get(
            reverse("home"),
            {"q": "منتشرشده"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "محصول منتشرشده")

    def test_homepage_search_does_not_find_draft_product(self):
        response = self.client.get(
            reverse("home"),
            {"q": "پیش‌نویس"},
        )

        self.assertNotContains(response, "محصول پیش‌نویس")

    def test_homepage_search_uses_search_section(self):
        response = self.client.get(
            reverse("home"),
            {"q": "محصول"},
        )

        self.assertContains(response, "نتایج جستجو")

from django.template import Context, Template


class RialFormattingTests(TestCase):

    def test_rial_format_uses_persian_digits(self):
        template = Template(
            "{% load storefront_tags %}{{ amount|rial }}"
        )

        result = template.render(
            Context({"amount": 1234567})
        )

        self.assertEqual(result, "۱٬۲۳۴٬۵۶۷")

    def test_rial_format_handles_zero(self):
        template = Template(
            "{% load storefront_tags %}{{ amount|rial }}"
        )

        result = template.render(
            Context({"amount": 0})
        )

        self.assertEqual(result, "۰")

    def test_rial_format_handles_missing_value(self):
        template = Template(
            "{% load storefront_tags %}{{ amount|rial }}"
        )

        result = template.render(
            Context({"amount": None})
        )

        self.assertEqual(result, "—")