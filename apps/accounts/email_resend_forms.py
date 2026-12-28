from django import forms


class ResendVerificationForm(forms.Form):
    email = forms.EmailField(
        label="آدرس ایمیل",
        widget=forms.EmailInput(
            attrs={
                "class": "form-input",
                "autocomplete": "email",
                "placeholder": "name@example.com",
            }
        ),
    )

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()