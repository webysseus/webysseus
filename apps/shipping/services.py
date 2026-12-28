from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.db.models import Q

from apps.shipping.models import ShippingRate


@dataclass(frozen=True)
class ShippingQuote:
    rate_id: int
    method_name: str
    method_code: str
    cost_rial: int
    estimated_min_days: int
    estimated_max_days: int
    is_free: bool


def get_available_shipping_rates(address):
    """
    Return active shipping rates for the customer's province and city.

    Exact city rules take precedence over province-wide rules.
    If at least one exact-city rate exists for a method, its
    province-wide rate for that same method is not also returned.
    """
    province = (address.province or "").strip()
    city = (address.city or "").strip()

    if not province:
        return ShippingRate.objects.none()

    rates = (
        ShippingRate.objects
        .filter(
            is_active=True,
            zone__is_active=True,
            method__is_active=True,
            zone__province__iexact=province,
        )
        .filter(
            Q(zone__city__iexact=city) | Q(zone__city="")
        )
        .select_related("zone", "method")
    )

    result = []
    best_rate_by_method = {}

    for rate in rates:
        current = best_rate_by_method.get(rate.method_id)

        # A city-specific rate takes precedence over a province rate.
        is_city_match = bool(rate.zone.city)
        current_is_city_match = bool(current and current.zone.city)

        if current is None or (is_city_match and not current_is_city_match):
            best_rate_by_method[rate.method_id] = rate

    result.extend(best_rate_by_method.values())
    return result


def quote_shipping(rate, subtotal_rial):
    """
    Calculate the final shipping price using integer Rial values.
    """
    if not rate.is_active or not rate.zone.is_active or not rate.method.is_active:
        raise ValidationError("این روش ارسال در حال حاضر فعال نیست.")

    if subtotal_rial < 0:
        raise ValidationError("مبلغ سفارش معتبر نیست.")

    is_free = (
        rate.free_shipping_threshold_rial is not None
        and subtotal_rial >= rate.free_shipping_threshold_rial
    )

    cost = 0 if is_free else rate.base_cost_rial

    return ShippingQuote(
        rate_id=rate.pk,
        method_name=rate.method.name,
        method_code=rate.method.code,
        cost_rial=cost,
        estimated_min_days=rate.estimated_min_days,
        estimated_max_days=rate.estimated_max_days,
        is_free=is_free,
    )


def get_shipping_quote_for_address(address, rate_id, subtotal_rial):
    """
    Re-check the selected rate against the address on the server.
    Never trust a shipping price submitted by the browser.
    """
    available_rates = get_available_shipping_rates(address)

    try:
        rate = next(
            item for item in available_rates
            if item.pk == int(rate_id)
        )
    except (StopIteration, TypeError, ValueError):
        raise ValidationError(
            "روش ارسال انتخاب‌شده برای این نشانی معتبر نیست."
        )

    return quote_shipping(rate, subtotal_rial)