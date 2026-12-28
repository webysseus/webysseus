from django.contrib.auth.decorators import user_passes_test
from django.views.decorators.http import require_POST

from allauth.socialaccount.providers.google.views import oauth2_login


# Google authentication must start through a POST request.
# This helps protect against unwanted cross-site login initiation.
@require_POST
def google_login(request):
    return oauth2_login(request)