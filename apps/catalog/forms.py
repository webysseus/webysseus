from django import forms

from apps.catalog.models import Category, ProductAttribute


class CategoryForm(forms.ModelForm):
    """Category creation and editing form."""

    class Meta:
        model = Category

        fields = [
            "name",
            "slug",
            "description",
            "parent",
            "image",
            "sort_order",
            "is_active",
            "seo_title",
            "seo_description",
        ]

        widgets = {
            "name": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "slug": forms.TextInput(
                attrs={"class": "form-control", "dir": "ltr"}
            ),
            "description": forms.Textarea(
                attrs={"class": "form-control", "rows": 4}
            ),
            "parent": forms.Select(
                attrs={"class": "form-control"}
            ),
            "sort_order": forms.NumberInput(
                attrs={"class": "form-control"}
            ),
            "seo_title": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "seo_description": forms.Textarea(
                attrs={"class": "form-control", "rows": 2}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["parent"].queryset = Category.objects.all()

        # A category cannot be its own parent or a descendant's parent.
        if self.instance.pk:
            excluded_ids = {self.instance.pk}
            pending = [self.instance.pk]

            while pending:
                current_id = pending.pop()

                child_ids = list(
                    Category.objects.filter(
                        parent_id=current_id
                    ).values_list("id", flat=True)
                )

                for child_id in child_ids:
                    if child_id not in excluded_ids:
                        excluded_ids.add(child_id)
                        pending.append(child_id)

            self.fields["parent"].queryset = (
                Category.objects.exclude(pk__in=excluded_ids)
            )


class ProductAttributeForm(forms.ModelForm):
    """Create and edit reusable product attributes."""

    class Meta:
        model = ProductAttribute

        fields = [
            "name",
            "code",
            "data_type",
            "unit",
            "choices",
            "is_filterable",
            "is_variant",
            "is_active",
        ]

        widgets = {
            "name": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "code": forms.TextInput(
                attrs={"class": "form-control", "dir": "ltr"}
            ),
            "data_type": forms.Select(
                attrs={"class": "form-control"}
            ),
            "unit": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "choices": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "dir": "ltr",
                    "placeholder": '["Black", "White", "Blue"]',
                }
            ),
        }



from .models import (
    Product,
    ProductAttributeValue,
    ProductImage,
    ProductVariant,
)


class ProductForm(forms.ModelForm):

    class Meta:
        model = Product
        fields = [
            "name",
            "slug",
            "sku",
            "barcode",
            "product_type",
            "status",
            "categories",
            "primary_category",
            "short_description",
            "description",
            "price_rial",
            "compare_at_price_rial",
            "seo_title",
            "seo_description",
            "is_featured",
            "published_at",
        ]

        widgets = {
            "description": forms.Textarea(attrs={"rows": 6}),
            "short_description": forms.Textarea(attrs={"rows": 3}),
        }


class ProductVariantForm(forms.ModelForm):
    class Meta:
        model = ProductVariant
        fields = [
            "name",
            "sku",
            "barcode",
            "option_values",
            "price_rial",
            "compare_at_price_rial",
            "is_active",
            "sort_order",
        ]

        widgets = {
            "option_values": forms.Textarea(attrs={"rows": 3}),
        }


class ProductAttributeValueForm(forms.ModelForm):
    class Meta:
        model = ProductAttributeValue
        fields = [
            "attribute",
            "text_value",
            "integer_value",
            "decimal_value",
            "boolean_value",
            "json_value",
        ]


class ProductImageForm(forms.ModelForm):
    class Meta:
        model = ProductImage
        fields = [
            "image",
            "alt_text",
            "is_primary",
            "sort_order",
        ]
