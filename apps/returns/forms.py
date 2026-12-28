from django import forms

from apps.orders.models import OrderItem
from .models import ReturnRequest


class ReturnRequestForm(forms.Form):
    reason = forms.CharField(
        label="دلیل درخواست",
        widget=forms.Textarea(
            attrs={
                "rows": 4,
                "placeholder": "دلیل مرجوعی یا درخواست بازپرداخت را توضیح دهید.",
            }
        ),
    )

    customer_notes = forms.CharField(
        label="توضیحات تکمیلی",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    request_type = forms.ChoiceField(
        label="نوع درخواست",
        choices=ReturnRequest.RequestType.choices,
    )

    def __init__(self, *args, order, **kwargs):
        super().__init__(*args, **kwargs)
        self.order = order

        self.order_items = order.items.all()

        for item in self.order_items:
            self.fields[f"item_{item.pk}"] = forms.IntegerField(
                label=f"{item.product_name} (حداکثر {item.quantity})",
                required=False,
                min_value=1,
                widget=forms.NumberInput(
                    attrs={
                        "min": 1,
                        "max": item.quantity,
                        "class": "form-input",
                    }
                ),
            )

    def get_selected_items(self):
        selected = {}

        for item in self.order_items:
            quantity = self.cleaned_data.get(f"item_{item.pk}")

            if quantity:
                selected[item.pk] = quantity

        return selected