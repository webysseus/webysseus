from datetime import date
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


User = get_user_model()


class AnalyticsAccessTests(TestCase):

    def setUp(self):
        self.customer = User.objects.create_user(
            username="analytics_customer",
            email="analytics-customer@example.com",
            password="test-password-123",
        )

        self.staff = User.objects.create_user(
            username="analytics_staff",
            email="analytics-staff@example.com",
            password="test-password-123",
            is_staff=True,
        )

    def test_customer_cannot_access_dashboard(self):
        self.client.force_login(self.customer)

        response = self.client.get(reverse("analytics:dashboard"))

        self.assertEqual(response.status_code, 302)

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse("analytics:dashboard"))

        self.assertEqual(response.status_code, 302)

    @patch("apps.analytics.views.get_dashboard_report")
    def test_staff_can_access_dashboard(self, report_mock):
        report_mock.return_value = {
            "sales": {
                "net_revenue": 0,
                "collected_total": 0,
                "order_count": 0,
                "average_order_value": 0,
                "discount_total": 0,
                "refund_total": 0,
                "refund_count": 0,
            },
            "daily_sales": [],
            "top_products": [],
            "order_statuses": [],
            "customers": {
                "customer_count": 0,
                "repeat_customer_count": 0,
            },
        }

        self.client.force_login(self.staff)

        response = self.client.get(reverse("analytics:dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "analytics/dashboard.html")

    def test_invalid_date_range_does_not_crash(self):
        self.client.force_login(self.staff)

        with patch("apps.analytics.views.get_dashboard_report") as report_mock:
            report_mock.return_value = {
                "sales": {},
                "daily_sales": [],
                "top_products": [],
                "order_statuses": [],
                "customers": {},
            }

            response = self.client.get(
                reverse("analytics:dashboard"),
                {
                    "start": "not-a-date",
                    "end": "also-not-a-date",
                },
            )

        self.assertEqual(response.status_code, 200)

    def test_csv_export_requires_staff(self):
        self.client.force_login(self.customer)

        response = self.client.get(reverse("analytics:sales_csv"))

        self.assertEqual(response.status_code, 302)

    def test_staff_can_download_sales_csv(self):
        self.client.force_login(self.staff)

        response = self.client.get(reverse("analytics:sales_csv"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Type"],
            "text/csv; charset=utf-8",
        )
        self.assertIn("attachment;", response["Content-Disposition"])

    def test_staff_can_download_refunds_csv(self):
        self.client.force_login(self.staff)

        response = self.client.get(reverse("analytics:refunds_csv"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Type"],
            "text/csv; charset=utf-8",
        )