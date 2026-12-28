from pathlib import Path

import environ



BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()

env.read_env(BASE_DIR / ".env")



SECRET_KEY = env("DJANGO_SECRET_KEY")

DEBUG = False

ALLOWED_HOSTS = env.list(
    "DJANGO_ALLOWED_HOSTS",
    default=["localhost", "127.0.0.1"],
)


INSTALLED_APPS = [
    # Django applications.
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sites",

    # Third-party authentication.
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",

    # Your existing Webysseus applications.
    "apps.accounts",

    "apps.catalog.apps.CatalogConfig",

    "apps.inventory.apps.InventoryConfig",

    "apps.storefront.apps.StorefrontConfig",

    "apps.cart.apps.CartConfig",

    "apps.orders.apps.OrdersConfig",

    "apps.payments.apps.PaymentsConfig",

    "apps.shipping.apps.ShippingConfig",

    "apps.returns.apps.ReturnsConfig",

    "apps.notifications.apps.NotificationsConfig",

    "apps.content.apps.ContentConfig",

    "apps.reviews.apps.ReviewsConfig",

    "apps.wishlist.apps.WishlistConfig",

    "apps.promotions.apps.PromotionsConfig",

    "apps.analytics.apps.AnalyticsConfig",
]

AUTH_USER_MODEL = "accounts.User"

AUTHENTICATION_BACKENDS = [
    # Our existing email/phone password authentication.
    "apps.accounts.backends.EmailOrPhoneBackend",

    # Google and other allauth social authentication.
    "allauth.account.auth_backends.AuthenticationBackend",
]

SITE_ID = 1

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",

    "whitenoise.middleware.WhiteNoiseMiddleware",

    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]



ROOT_URLCONF = "config.urls"

WSGI_APPLICATION = "config.wsgi.application"

ASGI_APPLICATION = "config.asgi.application"


TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",

        "DIRS": [
            BASE_DIR / "templates",
        ],

        "APP_DIRS": True,

        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.accounts.context_processors.social_auth_context",
                "apps.cart.context_processors.cart_context",
                "apps.notifications.context_processors.notification_context",
                "apps.storefront.context_processors.storefront_settings",
                "apps.wishlist.context_processors.wishlist_context",
            ],
        },
    },
]



DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",

        "NAME": BASE_DIR / "var" / "db.sqlite3",

        "OPTIONS": {
            "timeout": 20,
        },
    },
}



AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]


LANGUAGE_CODE = env(
    "DJANGO_LANGUAGE_CODE",
    default="fa",
)

TIME_ZONE = env(
    "DJANGO_TIME_ZONE",
    default="Asia/Tehran",
)

USE_I18N = True

USE_TZ = True

LANGUAGES = [
    ("fa", "فارسی"),
    ("en", "English"),
    ("ar", "العربية"),
]


STATIC_URL = "/static/"

STATIC_ROOT = BASE_DIR / "staticfiles"

STATICFILES_DIRS = [
    BASE_DIR / "static",
]



MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"


STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
        ),
    },
}


DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


LOGIN_URL = "/account/login/"

LOGIN_REDIRECT_URL = "/account/"

LOGOUT_REDIRECT_URL = "/account/login/"

# Public URL used when generating links inside emails.
# Change this to your real domain before production deployment.
PUBLIC_SITE_URL = env(
    "PUBLIC_SITE_URL",
    default="http://127.0.0.1:8000",
).rstrip("/")

# Sender identity used by Django's email system.
DEFAULT_FROM_EMAIL = env(
    "DEFAULT_FROM_EMAIL",
    default="Webysseus <no-reply@localhost>",
)

# Password-reset links expire after one hour.
PASSWORD_RESET_TIMEOUT = 60 * 60

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# ---------------------------------------------------------
# Google OAuth configuration
# ---------------------------------------------------------

GOOGLE_OAUTH_CLIENT_ID = env(
    "GOOGLE_OAUTH_CLIENT_ID",
    default="",
)

GOOGLE_OAUTH_CLIENT_SECRET = env(
    "GOOGLE_OAUTH_CLIENT_SECRET",
    default="",
)

# Only register a Google OAuth application when both
# credentials are configured.
_google_oauth_apps = []

if GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET:
    _google_oauth_apps = [
        {
            "client_id": GOOGLE_OAUTH_CLIENT_ID,
            "secret": GOOGLE_OAUTH_CLIENT_SECRET,
            "key": "",
        }
    ]

SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "APPS": _google_oauth_apps,

        "SCOPE": [
            "profile",
            "email",
        ],

        "AUTH_PARAMS": {
            "access_type": "online",
        },

        # Google is a trusted provider for verified email ownership.
        "VERIFIED_EMAIL": True,
        "EMAIL_AUTHENTICATION": True,

        "OAUTH_PKCE_ENABLED": True,
    },
}

# Automatically connect a Google identity to an existing account
# only when the provider supplies a verified matching email.
SOCIALACCOUNT_EMAIL_AUTHENTICATION = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True

# Google already verifies its email ownership.
# Our custom email verification system remains responsible
# for ordinary email/password registrations.
SOCIALACCOUNT_EMAIL_VERIFICATION = "none"

# Google is optional. Do not store unnecessary OAuth tokens.
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_STORE_TOKENS = False

# Starting OAuth must be a POST request, not a simple GET link.
SOCIALACCOUNT_LOGIN_ON_GET = False

# Modern allauth account configuration.
ACCOUNT_USER_MODEL_USERNAME_FIELD = "username"
ACCOUNT_USER_MODEL_EMAIL_FIELD = "email"
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = [
    "email*",
    "password1*",
    "password2*",
]

# Our own adapter synchronizes verified Google email status
# with the custom User.email_verified field.
SOCIALACCOUNT_ADAPTER = (
    "apps.accounts.adapters.WebysseusSocialAccountAdapter"
)

# Payment gateway configuration.
ACTIVE_PAYMENT_GATEWAY = env(
    "ACTIVE_PAYMENT_GATEWAY",
    default="zarinpal",
)

ZARINPAL_MERCHANT_ID = env(
    "ZARINPAL_MERCHANT_ID",
    default="",
)

ZARINPAL_SANDBOX = env.bool(
    "ZARINPAL_SANDBOX",
    default=True,
)