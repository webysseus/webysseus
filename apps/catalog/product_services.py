
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import (
    Product,
    ProductAttributeValue,
    ProductVariant,
)


@transaction.atomic
def create_product(
    *,
    name,
    slug,
    price_rial,
    categories,
    product_type=Product.ProductType.PHYSICAL,
    description="",
    short_description="",
    status=Product.Status.DRAFT,
):
    """
    Create a product with its categories.

    This service keeps product creation in one transaction.
    If any validation fails, the operation is rolled back.
    """

    product = Product(
        name=name,
        slug=slug,
        price_rial=price_rial,
        product_type=product_type,
        description=description,
        short_description=short_description,
        status=status,
    )

    product.full_clean()
    product.save()

    product.categories.set(categories)

    return product


@transaction.atomic
def set_product_attribute(
    *,
    product,
    attribute,
    value,
):
    """
    Create or update one typed product attribute.

    The value is validated against the attribute's data type.
    """

    value_fields = {
        "text": {"text_value": value},
        "color": {"text_value": value},
        "select": {"text_value": value},
        "integer": {"integer_value": value},
        "decimal": {"decimal_value": value},
        "boolean": {"boolean_value": value},
        "multiselect": {"json_value": value},
    }

    values = value_fields.get(attribute.data_type)

    if values is None:
        raise ValidationError("نوع ویژگی پشتیبانی نمی‌شود.")

    instance, _ = ProductAttributeValue.objects.get_or_create(
        product=product,
        attribute=attribute,
    )

    # Clear previous typed values before assigning the new one.
    instance.text_value = ""
    instance.integer_value = None
    instance.decimal_value = None
    instance.boolean_value = None
    instance.json_value = None

    for field, field_value in values.items():
        setattr(instance, field, field_value)

    instance.full_clean()
    instance.save()

    return instance


@transaction.atomic
def create_product_variant(
    *,
    product,
    name="",
    option_values=None,
    price_rial=None,
):
    """
    Create a validated product variant.
    """

    variant = ProductVariant(
        product=product,
        name=name,
        option_values=option_values or {},
        price_rial=price_rial,
    )

    variant.full_clean()
    variant.save()

    return variant
