from apps.storefront.models import StorefrontSettings


def storefront_settings(request):
    settings_object = StorefrontSettings.get_settings()

    return {
        "storefront": settings_object,
    }