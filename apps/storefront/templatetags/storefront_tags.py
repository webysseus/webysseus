from django import template


register = template.Library()


@register.filter
def rial(value):
    """
    Format an integer Rial amount with thousands separators
    and Persian digits. No floating-point conversion is used.
    """

    if value is None:
        return "—"

    try:
        formatted = f"{int(value):,}"
    except (TypeError, ValueError):
        return "—"

    formatted = formatted.replace(",", "٬")

    persian_digits = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

    return formatted.translate(persian_digits)