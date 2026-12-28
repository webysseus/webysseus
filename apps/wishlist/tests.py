from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import Product
from .models import WishlistItem

from django.db import IntegrityError


User = get_user_model()


class WishlistTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="wishlistuser",
            email="wishlist@example.com",
            password="test-password-123",
        )

        self.other_user = User.objects.create_user(
            username="otherwishlistuser",
            email="other-wishlist@example.com",
            password="test-password-123",
        )

        self.product = Product.objects.create(
            name="Test Product",
            slug="test-product",
            sku="WISH-001",
            status=Product.Status.PUBLISHED,
            price_rial=100000,
        )

    def test_customer_can_add_product(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                "wishlist:toggle",
                kwargs={"product_id": self.product.pk},
            ),
            {"next": reverse("wishlist:my_wishlist")},
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            WishlistItem.objects.filter(
                user=self.user,
                product=self.product,
            ).exists()
        )

    def test_toggle_removes_existing_product(self):
        WishlistItem.objects.create(
            user=self.user,
            product=self.product,
        )
        self.client.force_login(self.user)

        self.client.post(
            reverse(
                "wishlist:toggle",
                kwargs={"product_id": self.product.pk},
            ),
        )

        self.assertFalse(
            WishlistItem.objects.filter(
                user=self.user,
                product=self.product,
            ).exists()
        )

    def test_duplicate_saved_products_are_prevented(self):
        WishlistItem.objects.create(
        user=self.user,
        product=self.product,
    )

        with self.assertRaises(IntegrityError):
            with self.captureOnCommitCallbacks(execute=True):
                WishlistItem.objects.create(
                    user=self.user,
                    product=self.product,
                )

    def test_customer_cannot_remove_another_customers_item(self):
        WishlistItem.objects.create(
            user=self.other_user,
            product=self.product,
        )
        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                "wishlist:remove",
                kwargs={"product_id": self.product.pk},
            )
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            WishlistItem.objects.filter(
                user=self.other_user,
                product=self.product,
            ).exists()
        )

    def test_wishlist_page_requires_login(self):
        response = self.client.get(
            reverse("wishlist:my_wishlist")
        )

        self.assertEqual(response.status_code, 302)

    def test_customer_can_view_own_wishlist(self):
        WishlistItem.objects.create(
            user=self.user,
            product=self.product,
        )
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("wishlist:my_wishlist")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product.name)

    def test_wishlist_is_private_to_each_customer(self):
        WishlistItem.objects.create(
            user=self.user,
            product=self.product,
        )
        self.client.force_login(self.other_user)

        response = self.client.get(
            reverse("wishlist:my_wishlist")
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, self.product.name)

    def test_unpublished_product_cannot_be_saved(self):
        self.product.status = Product.Status.DRAFT
        self.product.save(update_fields=["status"])

        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                "wishlist:toggle",
                kwargs={"product_id": self.product.pk},
            )
        )

        self.assertEqual(response.status_code, 404)
        self.assertFalse(
            WishlistItem.objects.filter(user=self.user).exists()
        )