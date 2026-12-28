from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.catalog.models import Product
from apps.orders.models import Order
from .models import Coupon
from .services import validate_coupon


User = get_user_model()


class CouponValidationTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="coupon_customer",
            email="coupon@example.com",
            password="test-password-123",
        )

        now = timezone.now()

        self.coupon = Coupon.objects.create(
            code="WELCOME20",
            description="Test coupon",
            discount_type=Coupon.DiscountType.PERCENTAGE,
            discount_value=20,
            minimum_subtotal_rial=100000,
            maximum_discount_rial=500000,
            maximum_uses=10,
            maximum_uses_per_customer=2,
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=10),
            is_active=True,
        )

    def test_percentage_discount(self):
        coupon, discount = validate_coupon(
            code="WELCOME20",
            user=self.user,
            subtotal_rial=500000,
        )

        self.assertEqual(coupon.pk, self.coupon.pk)
        self.assertEqual(discount, 100000)

    def test_maximum_discount_is_applied(self):
        _, discount = validate_coupon(
            code="WELCOME20",
            user=self.user,
            subtotal_rial=5000000,
        )

        self.assertEqual(discount, 500000)

    def test_code_is_case_insensitive(self):
        _, discount = validate_coupon(
            code="welcome20",
            user=self.user,
            subtotal_rial=200000,
        )

        self.assertEqual(discount, 40000)

    def test_invalid_coupon_is_rejected(self):
        with self.assertRaises(ValidationError):
            validate_coupon(
                code="INVALID",
                user=self.user,
                subtotal_rial=200000,
            )

    def test_minimum_subtotal_is_enforced(self):
        with self.assertRaises(ValidationError):
            validate_coupon(
                code="WELCOME20",
                user=self.user,
                subtotal_rial=50000,
            )

    def test_inactive_coupon_is_rejected(self):
        self.coupon.is_active = False
        self.coupon.save()

        with self.assertRaises(ValidationError):
            validate_coupon(
                code="WELCOME20",
                user=self.user,
                subtotal_rial=200000,
            )

    def test_expired_coupon_is_rejected(self):
        self.coupon.valid_until = timezone.now() - timedelta(days=1)
        self.coupon.save()

        with self.assertRaises(ValidationError):
            validate_coupon(
                code="WELCOME20",
                user=self.user,
                subtotal_rial=200000,
            )

    def test_fixed_discount(self):
        self.coupon.discount_type = Coupon.DiscountType.FIXED
        self.coupon.discount_value = 50000
        self.coupon.save()

        _, discount = validate_coupon(
            code="WELCOME20",
            user=self.user,
            subtotal_rial=200000,
        )

        self.assertEqual(discount, 50000)

    def test_discount_never_exceeds_subtotal(self):
        self.coupon.discount_type = Coupon.DiscountType.FIXED
        self.coupon.discount_value = 500000
        self.coupon.save()

        _, discount = validate_coupon(
            code="WELCOME20",
            user=self.user,
            subtotal_rial=200000,
        )

        self.assertEqual(discount, 200000)

    def test_maximum_uses_is_enforced(self):
        self.coupon.maximum_uses = 1
        self.coupon.save()

        Order.objects.create(
            user=self.user,
            coupon=self.coupon,
            coupon_code_snapshot=self.coupon.code,
            discount_rial=20000,
            subtotal_rial=100000,
            total_rial=80000,
            recipient_name="Test Customer",
            recipient_phone="09120000000",
            province="Tehran",
            city="Tehran",
            address_line="Test address",
            postal_code="1234567890",
            expires_at=timezone.now() + timedelta(minutes=20),
        )

        with self.assertRaises(ValidationError):
            validate_coupon(
                code="WELCOME20",
                user=self.user,
                subtotal_rial=200000,
            )

    def test_per_customer_usage_limit_is_enforced(self):
        self.coupon.maximum_uses_per_customer = 1
        self.coupon.save()

        Order.objects.create(
            user=self.user,
            coupon=self.coupon,
            coupon_code_snapshot=self.coupon.code,
            discount_rial=20000,
            subtotal_rial=100000,
            total_rial=80000,
            recipient_name="Test Customer",
            recipient_phone="09120000000",
            province="Tehran",
            city="Tehran",
            address_line="Test address",
            postal_code="1234567890",
            expires_at=timezone.now() + timedelta(minutes=20),
        )

        with self.assertRaises(ValidationError):
            validate_coupon(
                code="WELCOME20",
                user=self.user,
                subtotal_rial=200000,
            )

    def test_expired_pending_order_does_not_consume_usage(self):
        self.coupon.maximum_uses = 1
        self.coupon.save()

        Order.objects.create(
            user=self.user,
            coupon=self.coupon,
            coupon_code_snapshot=self.coupon.code,
            discount_rial=20000,
            subtotal_rial=100000,
            total_rial=80000,
            recipient_name="Test Customer",
            recipient_phone="09120000000",
            province="Tehran",
            city="Tehran",
            address_line="Test address",
            postal_code="1234567890",
            expires_at=timezone.now() - timedelta(minutes=5),
        )

        _, discount = validate_coupon(
            code="WELCOME20",
            user=self.user,
            subtotal_rial=200000,
        )

        self.assertEqual(discount, 40000)