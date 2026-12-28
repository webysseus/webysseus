from django import forms

from .forms import EmailPasswordLoginForm


class VerifiedEmailPasswordLoginForm(EmailPasswordLoginForm):
    def clean(self):
        cleaned_data = super().clean()
        user = self.get_user()

        if user and user.email and not user.email_verified:
            raise forms.ValidationError(
                "ابتدا ایمیل خود را تأیید کنید. "
                "لینک تأیید را از ایمیل خود باز کنید."
            )

        return cleaned_data