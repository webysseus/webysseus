from django import forms

from apps.accounts.models import CustomerAddress
from apps.shipping.services import get_available_shipping_rates


class CheckoutForm(forms.Form):
    address = forms.ModelChoiceField(
        queryset=CustomerAddress.objects.none(),
        label="نشانی تحویل",
        empty_label="انتخاب نشانی",
    )

    shipping_rate = forms.ChoiceField(
        label="روش ارسال",
        choices=(),
    )

    customer_notes = forms.CharField(
        label="توضیحات سفارش",
        required=False,
        widget=forms.Textarea(attrs={
            "rows": 3,
            "placeholder": "توضیحات تکمیلی برای سفارش (اختیاری)",
        }),
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["address"].queryset = CustomerAddress.objects.filter(
            user=user
        ).order_by("-is_default", "-created_at")

        address = None

        address_id = (
            self.data.get("address")
            if self.is_bound
            else self.initial.get("address")
        )
        if address_id:
            address = self.fields["address"].queryset.filter(
                pk=address_id
            ).first()

        if address is None and not self.is_bound:
            address = self.fields["address"].queryset.first()

        if address:
            rates = get_available_shipping_rates(address)
            self.fields["shipping_rate"].choices = [
                (
                    str(rate.pk),
                    (
                        f"{rate.method.name} — "
                        f"{rate.base_cost_rial:,} ریال"
                        if rate.free_shipping_threshold_rial is None
                        else (
                            f"{rate.method.name} — "
                            f"{rate.base_cost_rial:,} ریال "
                            f"(ارسال رایگان برای سفارش‌های بالاتر از "
                            f"{rate.free_shipping_threshold_rial:,} ریال)"
                        )
                    ),
                )
                for rate in rates
            ]

        if not self.fields["shipping_rate"].choices:
            self.fields["shipping_rate"].choices = [
                ("", "برای این نشانی روش ارسالی تعریف نشده است")
            ]