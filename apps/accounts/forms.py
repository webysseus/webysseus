from django import forms

from .phone import normalize_phone_number


class PhoneOTPRequestForm(forms.Form):

    phone_number = forms.CharField(
        label="شماره موبایل",
        max_length=30,
        widget=forms.TextInput(
            attrs={
                "placeholder": "09123456789",
                "autocomplete": "tel",
                "inputmode": "tel",
                "class": "form-input",
                "dir": "ltr",
            }
        ),
    )

    def clean_phone_number(self):

        phone_number = self.cleaned_data["phone_number"]

        try:
            return normalize_phone_number(phone_number)
        except ValueError as exc:
            raise forms.ValidationError(
                "شماره موبایل معتبر نیست."
            ) from exc


class PhoneOTPVerifyForm(forms.Form):

    code = forms.CharField(
        label="کد تأیید",
        min_length=6,
        max_length=6,
        widget=forms.TextInput(
            attrs={
                "placeholder": "123456",
                "autocomplete": "one-time-code",
                "inputmode": "numeric",
                "class": "form-input otp-input",
                "dir": "ltr",
            }
        ),
    )

    def clean_code(self):

        code = self.cleaned_data["code"]

        code = code.translate(
            str.maketrans(
                "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
                "01234567890123456789",
            )
        )

        if not code.isdigit() or len(code) != 6:
            raise forms.ValidationError(
                "کد تأیید باید شامل ۶ رقم باشد."
            )

        return code


# Email/password authentication forms.
# These are separate from the phone OTP forms above.

from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError


User = get_user_model()


class EmailPasswordLoginForm(AuthenticationForm):
    """Authenticate using the existing email/phone authentication backend."""

    username = forms.CharField(
        label="ایمیل یا شماره موبایل",
        widget=forms.TextInput(
            attrs={
                "class": "form-input",
                "autocomplete": "username",
                "placeholder": "ایمیل یا شماره موبایل",
                "autofocus": True,
            }
        ),
    )

    password = forms.CharField(
        label="رمز عبور",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-input",
                "autocomplete": "current-password",
                "placeholder": "رمز عبور",
            }
        ),
    )


class RegistrationForm(forms.Form):
    """Create a customer account using an email address and password."""

    display_name = forms.CharField(
        label="نام نمایشی",
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "class": "form-input",
                "autocomplete": "name",
                "placeholder": "نام شما",
            }
        ),
    )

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

    password1 = forms.CharField(
        label="رمز عبور",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-input",
                "autocomplete": "new-password",
                "placeholder": "حداقل یک رمز عبور قوی انتخاب کنید",
            }
        ),
    )

    password2 = forms.CharField(
        label="تکرار رمز عبور",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-input",
                "autocomplete": "new-password",
                "placeholder": "رمز عبور را دوباره وارد کنید",
            }
        ),
    )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "این آدرس ایمیل قبلاً ثبت شده است."
            )

        return email

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data["password2"]

        if password1 and password1 != password2:
            raise forms.ValidationError(
                "رمزهای عبور با یکدیگر مطابقت ندارند."
            )

        validate_password(password2)
        return password2

    def save(self):
        """Create the account through the project's custom user manager."""

        return User.objects.create_user(
            email=self.cleaned_data["email"],
            display_name=self.cleaned_data["display_name"].strip(),
            password=self.cleaned_data["password1"],
        )