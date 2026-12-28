from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import Product
from apps.orders.models import Order, OrderItem

from .models import ProductReview
from .services import has_verified_purchase


User = get_user_model()


class ProductReviewTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="reviewer",
            email="reviewer@example.com",
            password="test-password-123",
        )

        self.other_user = User.objects.create_user(
            username="other",
            email="other@example.com",
            password="test-password-123",
        )

        self.product = Product.objects.create(
            name="Test product",
            slug="test-product",
            status=Product.Status.PUBLISHED,
            price_rial=100000,
        )

        self.review = ProductReview.objects.create(
            product=self.product,
            user=self.user,
            rating=5,
            title="عالی",
            body="تجربه خوبی بود.",
            status=ProductReview.Status.APPROVED,
        )

    def test_one_review_per_customer_per_product(self):
        from django.db import IntegrityError, transaction

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                ProductReview.objects.create(
                    product=self.product,
                    user=self.user,
                    rating=4,
                    title="دیدگاه دوم",
                    body="متن دوم",
                )

    def test_other_user_cannot_edit_review(self):
        self.client.force_login(self.other_user)

        response = self.client.get(
            reverse(
                "reviews:edit",
                kwargs={"review_id": self.review.pk},
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_owner_can_edit_review(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse(
                "reviews:edit",
                kwargs={"review_id": self.review.pk},
            )
        )

        self.assertEqual(response.status_code, 200)

    def test_unpaid_order_is_not_verified(self):
        order = Order.objects.create(
            user=self.user,
            status=Order.Status.PENDING_PAYMENT,
            recipient_name="Test",
            recipient_phone="09120000000",
            province="Test",
            city="Test",
            address_line="Test address",
            postal_code="1234567890",
            expires_at="2035-01-01T00:00:00Z",
        )

        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            product_sku=self.product.sku,
            unit_price_rial=100000,
            quantity=1,
            line_total_rial=100000,
        )

        self.assertFalse(
            has_verified_purchase(self.user, self.product)
        )

    def test_paid_order_is_verified(self):
        order = Order.objects.create(
            user=self.user,
            status=Order.Status.PAID,
            recipient_name="Test",
            recipient_phone="09120000000",
            province="Test",
            city="Test",
            address_line="Test address",
            postal_code="1234567890",
            expires_at="2035-01-01T00:00:00Z",
        )

        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            product_sku=self.product.sku,
            unit_price_rial=100000,
            quantity=1,
            line_total_rial=100000,
        )

        self.assertTrue(
            has_verified_purchase(self.user, self.product)
        )

    def test_rejected_order_is_not_verified(self):
        order = Order.objects.create(
            user=self.user,
            status=Order.Status.CANCELLED,
            recipient_name="Test",
            recipient_phone="09120000000",
            province="Test",
            city="Test",
            address_line="Test address",
            postal_code="1234567890",
            expires_at="2035-01-01T00:00:00Z",
        )

        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            product_sku=self.product.sku,
            unit_price_rial=100000,
            quantity=1,
            line_total_rial=100000,
        )

        self.assertFalse(
            has_verified_purchase(self.user, self.product)
        )

    def test_only_approved_reviews_are_public(self):
        ProductReview.objects.create(
            product=self.product,
            user=self.other_user,
            rating=1,
            title="در انتظار بررسی",
            body="این دیدگاه هنوز تأیید نشده است.",
            status=ProductReview.Status.PENDING,
        )

        public_reviews = ProductReview.objects.filter(
            product=self.product,
            status=ProductReview.Status.APPROVED,
        )

        self.assertEqual(public_reviews.count(), 1)
        self.assertEqual(public_reviews.first().rating, 5)

    def test_approval_changes_review_status(self):
        self.review.approve()
        self.review.refresh_from_db()

        self.assertEqual(
            self.review.status,
            ProductReview.Status.APPROVED,
        )
        self.assertIsNotNone(self.review.moderated_at)

    def test_rejection_changes_review_status(self):
        self.review.reject()
        self.review.refresh_from_db()

        self.assertEqual(
            self.review.status,
            ProductReview.Status.REJECTED,
        )
        self.assertIsNotNone(self.review.moderated_at)