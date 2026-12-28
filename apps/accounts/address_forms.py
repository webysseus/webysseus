import re

from django import forms

from apps.accounts.models import CustomerAddress


PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩"
ENGLISH_DIGITS = "0123456789"


def to_english_digits(value):
    """Convert Persian and Arabic numerals to English numerals."""
    translation = str.maketrans(
        PERSIAN_DIGITS + ARABIC_DIGITS,
        ENGLISH_DIGITS + ENGLISH_DIGITS,
    )
    return str(value).translate(translation)


def normalize_iranian_mobile(value):
    """
    Normalize an Iranian mobile number to +989XXXXXXXXX.

    Accepted examples:
    09123456789
    +989123456789
    989123456789
    00989123456789
    """

    value = to_english_digits(value or "").strip()

    # Remove common separators.
    value = re.sub(r"[\s\-()]", "", value)

    if value.startswith("0098"):
        value = "+98" + value[4:]
    elif value.startswith("98"):
        value = "+" + value
    elif value.startswith("09"):
        value = "+98" + value[1:]

    if not re.fullmatch(r"\+989\d{9}", value):
        raise forms.ValidationError(
            "شماره موبایل معتبر ایران وارد کنید."
        )

    return value


class CustomerProfileForm(forms.Form):
    """Edit the customer's basic personal information."""

    display_name = forms.CharField(
        label="نام نمایشی",
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "نامی که در حساب شما نمایش داده می‌شود",
            }
        ),
    )

    first_name = forms.CharField(
        label="نام",
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )

    last_name = forms.CharField(
        label="نام خانوادگی",
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )


class CustomerAddressForm(forms.ModelForm):
    """Validate and save an Iranian delivery address."""

    class Meta:
        model = CustomerAddress
        fields = [
            "recipient_name",
            "recipient_phone",
            "province",
            "city",
            "address_line",
            "alley",
            "building_number",
            "unit",
            "postal_code",
            "additional_notes",
        ]

        labels = {
            "recipient_name": "نام تحویل‌گیرنده",
            "recipient_phone": "شماره موبایل تحویل‌گیرنده",
            "province": "استان",
            "city": "شهر",
            "address_line": "نشانی اصلی",
            "alley": "کوچه",
            "building_number": "پلاک",
            "unit": "واحد",
            "postal_code": "کد پستی",
            "additional_notes": "توضیحات تکمیلی",
        }

        widgets = {
            "recipient_name": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "recipient_phone": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "inputmode": "tel",
                    "placeholder": "09123456789",
                }
            ),
            "province": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "city": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "address_line": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "خیابان، محله و نشانی دقیق",
                }
            ),
            "alley": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "building_number": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "unit": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "postal_code": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "inputmode": "numeric",
                    "maxlength": "10",
                }
            ),
            "additional_notes": forms.TextInput(
                attrs={"class": "form-control"}
            ),
        }

    def clean_recipient_phone(self):
        return normalize_iranian_mobile(
            self.cleaned_data["recipient_phone"]
        )

    def clean_postal_code(self):
        postal_code = to_english_digits(
            self.cleaned_data["postal_code"]
        ).strip()

        if not re.fullmatch(r"\d{10}", postal_code):
            raise forms.ValidationError(
                "کد پستی باید دقیقاً ۱۰ رقم باشد."
            )

        return postal_code