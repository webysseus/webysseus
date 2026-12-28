from uuid import uuid4

from allauth.socialaccount.adapter import DefaultSocialAccountAdapter

from django.contrib.auth import get_user_model


User = get_user_model()


class WebysseusSocialAccountAdapter(DefaultSocialAccountAdapter):

    def populate_user(self, request, sociallogin, data):

        user = super().populate_user(
            request,
            sociallogin,
            data,
        )
        email = (data.get("email") or "").strip().lower()

        if email:
            user.email = email

        display_name = (
            data.get("name")
            or " ".join(
                part
                for part in [
                    data.get("first_name", ""),
                    data.get("last_name", ""),
                ]
                if part
            )
        ).strip()

        if display_name:
            user.display_name = display_name[:150]

        if not user.username:
            username = uuid4().hex

            while User.objects.filter(username=username).exists():
                username = uuid4().hex

            user.username = username

        return user

    def save_user(self, request, sociallogin, form=None):

        user = super().save_user(
            request,
            sociallogin,
            form=form,
        )

        verified_emails = {
            address.email.strip().lower()
            for address in sociallogin.email_addresses
            if address.verified
        }

        if user.email and user.email.strip().lower() in verified_emails:
            user.email_verified = True
            user.save(update_fields=["email_verified"])

        return user

    def authenticate_by_email(self, sociallogin):
        result = super().authenticate_by_email(sociallogin)

        if result is None:
            return None

        user, matched_email = result

        if (
            user.email
            and matched_email.strip().lower()
            == user.email.strip().lower()
            and not user.email_verified
        ):
            user.email_verified = True
            user.save(update_fields=["email_verified"])

        return result