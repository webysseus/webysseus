from django import template


register = template.Library()


@register.filter
def effective_variant_price(variant, product):
    """
    Return the variant-specific price when available.

    Otherwise, use the parent product's base price.
    """

    if variant.price_rial is not None:
        return variant.price_rial

    return product.price_rial


@register.filter
def attribute_display(attribute_value):
    """Convert a product attribute value into customer-friendly text."""

    attribute = attribute_value.attribute

    if attribute.data_type in {
        "text",
        "select",
        "color",
    }:
        value = attribute_value.text_value

    elif attribute.data_type == "integer":
        value = attribute_value.integer_value

    elif attribute.data_type == "decimal":
        value = attribute_value.decimal_value

    elif attribute.data_type == "boolean":
        value = (
            "بله"
            if attribute_value.boolean_value
            else "خیر"
        )

    elif attribute.data_type == "multiselect":
        values = attribute_value.json_value or []
        value = "، ".join(str(item) for item in values)

    else:
        value = ""

    if value is None or value == "":
        return "—"

    if attribute.unit:
        return f"{value} {attribute.unit}"

    return str(value)