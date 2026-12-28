from django.urls import reverse

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.email_security import (
    create_email_verification_token,
    verify_email_token,
)

from types import SimpleNamespace
from unittest.mock import patch


from apps.accounts.adapters import WebysseusSocialAccountAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter

class AccountPageTests(TestCase):

    def test_phone_login_page_loads(self):
        response = self.client.get("/account/login/")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/phone_login.html")

    def test_verification_page_requires_pending_phone(self):
        response = self.client.get("/account/login/verify/")

        self.assertRedirects(response, "/account/login/")

    def test_verification_page_loads_with_pending_phone(self):
        session = self.client.session
        session["webysseus_pending_phone_otp"] = "+989121234567"
        session.save()

        response = self.client.get("/account/login/verify/")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/verify_phone.html")

    def test_dashboard_requires_authentication(self):
        response = self.client.get("/account/")

        self.assertEqual(response.status_code, 302)
        self.assertIn("/account/login/", response.url)


User = get_user_model()


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    PUBLIC_SITE_URL="http://testserver",
)
class EmailVerificationTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="verification-test-user",
            email="verification@example.com",
            password="StrongTestPassword!2026",
            display_name="Verification Test",
        )

    def test_registration_sends_verification_email(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "display_name": "New Customer",
                "email": "newcustomer@example.com",
                "password1": "StrongTestPassword!2026",
                "password2": "StrongTestPassword!2026",
            },
        )

        self.assertRedirects(
            response,
            reverse("accounts:verification_pending"),
        )

        self.assertEqual(len(mail.outbox), 1)

        new_user = User.objects.get(
            email="newcustomer@example.com",
        )

        self.assertFalse(new_user.email_verified)

    def test_verification_token_marks_email_verified(self):
        token = create_email_verification_token(self.user)

        success, verified_user = verify_email_token(token)

        self.assertTrue(success)
        self.assertEqual(verified_user.pk, self.user.pk)

        self.user.refresh_from_db()
        self.assertTrue(self.user.email_verified)

    def test_invalid_token_does_not_verify_email(self):
        success, verified_user = verify_email_token("invalid-token")

        self.assertFalse(success)
        self.assertIsNone(verified_user)

        self.user.refresh_from_db()
        self.assertFalse(self.user.email_verified)

    def test_unverified_user_cannot_password_login(self):
        response = self.client.post(
            reverse("accounts:email_login"),
            {
                "username": "verification@example.com",
                "password": "StrongTestPassword!2026",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_verified_user_can_password_login(self):
        self.user.email_verified = True
        self.user.save(update_fields=["email_verified"])

        response = self.client.post(
            reverse("accounts:email_login"),
            {
                "username": "verification@example.com",
                "password": "StrongTestPassword!2026",
            },
        )

        self.assertRedirects(
            response,
            reverse("accounts:dashboard"),
        )

    def test_verification_email_resend_page_loads(self):
        response = self.client.get(
            reverse("accounts:resend_verification_email"),
        )

        self.assertEqual(response.status_code, 200)


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class PasswordRecoveryTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="password-reset-user",
            email="reset@example.com",
            password="StrongTestPassword!2026",
            display_name="Password Reset Test",
        )
        self.user.email_verified = True
        self.user.save(update_fields=["email_verified"])

    def test_password_reset_page_loads(self):
        response = self.client.get(
            reverse("accounts:password_reset"),
        )

        self.assertEqual(response.status_code, 200)

    def test_password_reset_sends_email(self):
        response = self.client.post(
            reverse("accounts:password_reset"),
            {"email": "reset@example.com"},
        )

        self.assertRedirects(
            response,
            reverse("accounts:password_reset_done"),
        )

        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("password-reset", mail.outbox[0].body)

    def test_password_reset_unknown_email_does_not_reveal_account(self):
        response = self.client.post(
            reverse("accounts:password_reset"),
            {"email": "unknown@example.com"},
        )

        self.assertRedirects(
            response,
            reverse("accounts:password_reset_done"),
        )

        self.assertEqual(len(mail.outbox), 0)

class GoogleOAuthConfigurationTests(TestCase):
    """Test the Google OAuth entry point and button configuration."""

    def test_google_login_route_exists(self):
        url = reverse("google_login")

        self.assertEqual(
            url,
            "/oauth/google/login/",
        )

    def test_google_login_requires_post(self):
        response = self.client.get(
            reverse("google_login"),
        )

        # OAuth initiation must not happen through a plain GET request.
        self.assertEqual(response.status_code, 405)

    @override_settings(
        GOOGLE_OAUTH_CLIENT_ID="",
        GOOGLE_OAUTH_CLIENT_SECRET="",
    )
    def test_google_button_is_hidden_without_credentials(self):
        response = self.client.get(
            reverse("accounts:email_login"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            response.context["GOOGLE_OAUTH_ENABLED"]
        )

    @override_settings(
        GOOGLE_OAUTH_CLIENT_ID="test-client-id",
        GOOGLE_OAUTH_CLIENT_SECRET="test-client-secret",
    )
    def test_google_button_is_enabled_with_credentials(self):
        response = self.client.get(
            reverse("accounts:email_login"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            response.context["GOOGLE_OAUTH_ENABLED"]
        )


class GoogleOAuthAdapterTests(TestCase):
    """Test synchronization between Google identity and local users."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="google-link-test",
            email="google-link@example.com",
            password="StrongTestPassword!2026",
            display_name="Google Link Test",
        )

    def test_verified_google_email_marks_existing_user_verified(self):
        sociallogin = SimpleNamespace()

        with patch.object(
            DefaultSocialAccountAdapter,
            "authenticate_by_email",
            return_value=(self.user, self.user.email),
        ):
            adapter = WebysseusSocialAccountAdapter()
            result = adapter.authenticate_by_email(sociallogin)

        self.assertEqual(result[0].pk, self.user.pk)

        self.user.refresh_from_db()

        self.assertTrue(self.user.email_verified)

    def test_new_google_user_with_verified_email_is_verified(self):
        sociallogin = SimpleNamespace(
            email_addresses=[
                SimpleNamespace(
                    email="new-google@example.com",
                    verified=True,
                )
            ]
        )

        new_user = User.objects.create_user(
            username="new-google-user",
            email="new-google@example.com",
            password=None,
        )

        with patch.object(
            DefaultSocialAccountAdapter,
            "save_user",
            return_value=new_user,
        ):
            adapter = WebysseusSocialAccountAdapter()
            adapter.save_user(
                request=None,
                sociallogin=sociallogin,
            )

        new_user.refresh_from_db()

        self.assertTrue(new_user.email_verified)

    def test_unverified_provider_email_is_not_marked_verified(self):
        sociallogin = SimpleNamespace(
            email_addresses=[
                SimpleNamespace(
                    email="google-link@example.com",
                    verified=False,
                )
            ]
        )

        with patch.object(
            DefaultSocialAccountAdapter,
            "save_user",
            return_value=self.user,
        ):
            adapter = WebysseusSocialAccountAdapter()
            adapter.save_user(
                request=None,
                sociallogin=sociallogin,
            )

        self.user.refresh_from_db()

        self.assertFalse(self.user.email_verified)