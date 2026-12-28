from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.accounts.models import CustomerAddress
from apps.shipping.models import ShippingMethod, ShippingRate, ShippingZone
from apps.shipping.services import (
    get_available_shipping_rates,
    get_shipping_quote_for_address,
)


class ShippingServiceTests(TestCase):

    def setUp(self):
        self.method = ShippingMethod.objects.create(
            name="پست پیشتاز",
            code="post-pishtaz-test",
            method_type=ShippingMethod.MethodType.POST,
        )

        self.zone = ShippingZone.objects.create(
            name="تهران",
            province="تهران",
            city="",
        )

        self.rate = ShippingRate.objects.create(
            zone=self.zone,
            method=self.method,
            base_cost_rial=800000,
            free_shipping_threshold_rial=20000000,
            estimated_min_days=2,
            estimated_max_days=4,
        )

    def test_province_wide_rate_is_available(self):
        """A province-wide rate should match a city in that province."""
        address = CustomerAddress.objects.create(
            user=self._create_user(),
            recipient_name="Test Customer",
            recipient_phone="09123456789",
            province="تهران",
            city="کرج",
            address_line="Test address",
            postal_code="1234567890",
        )

        rates = get_available_shipping_rates(address)

        self.assertEqual(len(rates), 1)
        self.assertEqual(rates[0].pk, self.rate.pk)

    def test_shipping_quote_uses_base_cost(self):
        quote = get_shipping_quote_for_address(
            address=self._create_address(),
            rate_id=self.rate.pk,
            subtotal_rial=10000000,
        )

        self.assertEqual(quote.cost_rial, 800000)
        self.assertFalse(quote.is_free)

    def test_free_shipping_threshold(self):
        quote = get_shipping_quote_for_address(
            address=self._create_address(),
            rate_id=self.rate.pk,
            subtotal_rial=20000000,
        )

        self.assertEqual(quote.cost_rial, 0)
        self.assertTrue(quote.is_free)

    def test_invalid_rate_for_address_is_rejected(self):
        address = self._create_address()
        other_zone = ShippingZone.objects.create(
            name="اصفهان",
            province="اصفهان",
        )

        other_rate = ShippingRate.objects.create(
            zone=other_zone,
            method=self.method,
            base_cost_rial=500000,
        )

        with self.assertRaises(ValidationError):
            get_shipping_quote_for_address(
                address=address,
                rate_id=other_rate.pk,
                subtotal_rial=1000000,
            )

    def _create_user(self):
        from apps.accounts.models import User

        return User.objects.create_user(
            username="shipping-test-user",
            password="test-password",
            email="shipping-test@example.com",
        )

    def _create_address(self):
        return CustomerAddress.objects.create(
            user=self._create_user(),
            recipient_name="Test Customer",
            recipient_phone="09123456789",
            province="تهران",
            city="تهران",
            address_line="Test address",
            postal_code="1234567890",
        )