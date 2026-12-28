from django.conf import settings

from .zarinpal import ZarinpalGateway


def get_gateway(provider):
    """Return the configured payment gateway adapter."""

    if provider == "zarinpal":
        return ZarinpalGateway()

    # Future adapters:
    # if provider == "zibal":
    #     return ZibalGateway()
    #
    # if provider == "idpay":
    #     return IDPayGateway()

    raise ValueError(f"Unsupported payment provider: {provider}")


def get_active_gateway():
    provider = settings.ACTIVE_PAYMENT_GATEWAY
    return provider, get_gateway(provider)