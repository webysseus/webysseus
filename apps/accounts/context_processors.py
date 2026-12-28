from django.conf import settings


def social_auth_context(request):

    return {
        "GOOGLE_OAUTH_ENABLED": bool(
            settings.GOOGLE_OAUTH_CLIENT_ID
            and settings.GOOGLE_OAUTH_CLIENT_SECRET
        ),
    }