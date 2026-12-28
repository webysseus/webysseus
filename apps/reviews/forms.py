from django import forms

from .models import ProductReview


class ProductReviewForm(forms.ModelForm):

    class Meta:
        model = ProductReview

        fields = [
            "rating",
            "title",
            "body",
        ]

        widgets = {
            "rating": forms.Select(
                choices=[
                    (5, "۵ ستاره - عالی"),
                    (4, "۴ ستاره - خوب"),
                    (3, "۳ ستاره - متوسط"),
                    (2, "۲ ستاره - ضعیف"),
                    (1, "۱ ستاره - بسیار ضعیف"),
                ],
                attrs={"class": "review-form-control"},
            ),

            "title": forms.TextInput(
                attrs={
                    "class": "review-form-control",
                    "placeholder": "خلاصه تجربه شما",
                    "maxlength": "150",
                }
            ),

            "body": forms.Textarea(
                attrs={
                    "class": "review-form-control",
                    "rows": 5,
                    "placeholder": "تجربه خود از این محصول را بنویسید...",
                    "maxlength": "5000",
                }
            ),
        }

        labels = {
            "rating": "امتیاز شما",
            "title": "عنوان دیدگاه",
            "body": "متن دیدگاه",
        }