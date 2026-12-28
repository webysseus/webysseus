from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import CustomerAddress


User = get_user_model()


class CustomerAddressTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="customer-one",
            email="customer@example.com",
            password="StrongTestPassword!2026",
        )

        self.other_user = User.objects.create_user(
            username="customer-two",
            email="other@example.com",
            password="StrongTestPassword!2026",
        )

        self.client.force_login(self.user)

        self.address_data = {
            "recipient_name": "علی رضایی",
            "recipient_phone": "09123456789",
            "province": "تهران",
            "city": "تهران",
            "address_line": "خیابان ولیعصر، پلاک ۱۰",
            "alley": "کوچه اول",
            "building_number": "۱۰",
            "unit": "۲",
            "postal_code": "1234567890",
            "additional_notes": "",
        }

    def create_address(self, user, **overrides):
        data = {
            "recipient_name": "علی رضایی",
            "recipient_phone": "+989123456789",
            "province": "تهران",
            "city": "تهران",
            "address_line": "خیابان ولیعصر، پلاک ۱۰",
            "postal_code": "1234567890",
            "is_default": False,
        }
        data.update(overrides)
        return CustomerAddress.objects.create(user=user, **data)

    def test_profile_requires_login(self):
        self.client.logout()

        response = self.client.get(
            reverse("accounts:profile")
        )

        self.assertEqual(response.status_code, 302)

    def test_customer_can_update_profile(self):
        response = self.client.post(
            reverse("accounts:profile"),
            {
                "display_name": "علی",
                "first_name": "علی",
                "last_name": "رضایی",
            },
        )

        self.assertRedirects(
            response,
            reverse("accounts:profile"),
        )

        self.user.refresh_from_db()

        self.assertEqual(self.user.display_name, "علی")
        self.assertEqual(self.user.first_name, "علی")

    def test_customer_can_create_address(self):
        response = self.client.post(
            reverse("accounts:address_create"),
            self.address_data,
        )

        self.assertRedirects(
            response,
            reverse("accounts:address_list"),
        )

        address = CustomerAddress.objects.get(user=self.user)

        self.assertEqual(address.recipient_phone, "+989123456789")
        self.assertTrue(address.is_default)

    def test_persian_mobile_number_is_normalized(self):
        data = self.address_data.copy()
        data["recipient_phone"] = "۰۹۱۲۳۴۵۶۷۸۹"

        response = self.client.post(
            reverse("accounts:address_create"),
            data,
        )

        self.assertEqual(response.status_code, 302)

        address = CustomerAddress.objects.get(user=self.user)

        self.assertEqual(address.recipient_phone, "+989123456789")

    def test_invalid_mobile_number_is_rejected(self):
        data = self.address_data.copy()
        data["recipient_phone"] = "12345"

        response = self.client.post(
            reverse("accounts:address_create"),
            data,
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            CustomerAddress.objects.filter(user=self.user).exists()
        )

    def test_invalid_postal_code_is_rejected(self):
        data = self.address_data.copy()
        data["postal_code"] = "12345"

        response = self.client.post(
            reverse("accounts:address_create"),
            data,
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            CustomerAddress.objects.filter(user=self.user).exists()
        )

    def test_customer_can_have_multiple_addresses(self):
        self.create_address(self.user, is_default=True)

        data = self.address_data.copy()
        data["city"] = "کرج"

        response = self.client.post(
            reverse("accounts:address_create"),
            data,
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            CustomerAddress.objects.filter(user=self.user).count(),
            2,
        )

    def test_customer_can_change_default_address(self):
        first = self.create_address(
            self.user,
            is_default=True,
        )
        second = self.create_address(
            self.user,
            is_default=False,
        )

        response = self.client.post(
            reverse(
                "accounts:address_set_default",
                args=[second.pk],
            )
        )

        self.assertEqual(response.status_code, 302)

        first.refresh_from_db()
        second.refresh_from_db()

        self.assertFalse(first.is_default)
        self.assertTrue(second.is_default)

    def test_customer_cannot_edit_another_users_address(self):
        address = self.create_address(self.other_user)

        response = self.client.get(
            reverse(
                "accounts:address_edit",
                args=[address.pk],
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_customer_cannot_delete_another_users_address(self):
        address = self.create_address(self.other_user)

        response = self.client.post(
            reverse(
                "accounts:address_delete",
                args=[address.pk],
            )
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            CustomerAddress.objects.filter(pk=address.pk).exists()
        )

    def test_deleting_default_selects_replacement(self):
        first = self.create_address(
            self.user,
            is_default=True,
        )
        second = self.create_address(
            self.user,
            is_default=False,
        )

        response = self.client.post(
            reverse(
                "accounts:address_delete",
                args=[first.pk],
            )
        )

        self.assertEqual(response.status_code, 302)

        second.refresh_from_db()
        self.assertTrue(second.is_default)

    def test_delete_requires_post(self):
        address = self.create_address(self.user)

        response = self.client.get(
            reverse(
                "accounts:address_delete",
                args=[address.pk],
            )
        )

        self.assertEqual(response.status_code, 405)
        self.assertTrue(
            CustomerAddress.objects.filter(pk=address.pk).exists()
        )

    def test_address_list_only_shows_current_users_addresses(self):
        own_address = self.create_address(self.user)
        other_address = self.create_address(self.other_user)

        response = self.client.get(
            reverse("accounts:address_list")
        )

        self.assertEqual(response.status_code, 200)

        displayed_addresses = list(response.context["addresses"])

        self.assertIn(own_address, displayed_addresses)
        self.assertNotIn(other_address, displayed_addresses)