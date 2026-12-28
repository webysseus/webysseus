
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

from .base import *


def env_bool(name, default=False):
    """Read a boolean environment variable."""
    value = os.getenv(name)

    if value is None:
        return default

    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_list(name, default=None):
    """Read comma-separated environment variables."""
    value = os.getenv(name, "")

    result = [
        item.strip()
        for item in value.split(",")
        if item.strip()
    ]

    return result or (default or [])


# ---------------------------------------------------------
# Core application configuration
# ---------------------------------------------------------

DEBUG = False

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "").strip()

if len(SECRET_KEY) < 50:
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY must contain at least 50 characters."
    )

ALLOWED_HOSTS = env_list(
    "DJANGO_ALLOWED_HOSTS",
    default=[".onrender.com", "localhost", "127.0.0.1"],
)

CSRF_TRUSTED_ORIGINS = env_list(
    "DJANGO_CSRF_TRUSTED_ORIGINS",
    default=["https://*.onrender.com"],
)


# ---------------------------------------------------------
# SQLite database for the temporary demo
# ---------------------------------------------------------

DATABASE_PATH = Path(
    os.getenv(
        "DJANGO_DB_PATH",
        "/tmp/webysseus.sqlite3",
    )
)

DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATABASE_PATH,
        "OPTIONS": {
            "timeout": 30,
        },
    }
}


# ---------------------------------------------------------
# Static files
# ---------------------------------------------------------

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": (
            "whitenoise.storage."
            "CompressedManifestStaticFilesStorage"
        ),
    },
}


# ---------------------------------------------------------
# Uploaded media
# ---------------------------------------------------------

MEDIA_URL = "/media/"

MEDIA_ROOT = Path(
    os.getenv(
        "DJANGO_MEDIA_ROOT",
        "/tmp/webysseus-media",
    )
)

MEDIA_ROOT.mkdir(parents=True, exist_ok=True)

# Only enable Django media serving for this temporary demo.
DEMO_SERVE_MEDIA = env_bool(
    "DEMO_SERVE_MEDIA",
    default=True,
)


# ---------------------------------------------------------
# HTTPS and browser security
# ---------------------------------------------------------

SECURE_SSL_REDIRECT = env_bool(
    "DJANGO_SECURE_SSL_REDIRECT",
    default=True,
)

SESSION_COOKIE_SECURE = env_bool(
    "DJANGO_SESSION_COOKIE_SECURE",
    default=True,
)

CSRF_COOKIE_SECURE = env_bool(
    "DJANGO_CSRF_COOKIE_SECURE",
    default=True,
)

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"

# Render terminates HTTPS at its proxy.
SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https",
)

# HSTS remains disabled until a permanent domain is configured.
SECURE_HSTS_SECONDS = int(
    os.getenv("DJANGO_SECURE_HSTS_SECONDS", "0")
)

SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool(
    "DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS",
    default=False,
)

SECURE_HSTS_PRELOAD = env_bool(
    "DJANGO_SECURE_HSTS_PRELOAD",
    default=False,
)


# ---------------------------------------------------------
# Email: console only, no SMTP dependency
# ---------------------------------------------------------

EMAIL_BACKEND = (
    "django.core.mail.backends.console.EmailBackend"
)

DEFAULT_FROM_EMAIL = os.getenv(
    "DEFAULT_FROM_EMAIL",
    "Webysseus <noreply@example.com>",
)

SERVER_EMAIL = DEFAULT_FROM_EMAIL


# ---------------------------------------------------------
# Demo payment configuration
# ---------------------------------------------------------

ZARINPAL_SANDBOX = True

ACTIVE_PAYMENT_GATEWAY = os.getenv(
    "ACTIVE_PAYMENT_GATEWAY",
    "zarinpal",
)


# ---------------------------------------------------------
# Public website URL
# ---------------------------------------------------------

RENDER_HOSTNAME = os.getenv(
    "RENDER_EXTERNAL_HOSTNAME",
    "",
).strip()

PUBLIC_SITE_URL = os.getenv(
    "PUBLIC_SITE_URL",
    f"https://{RENDER_HOSTNAME}" if RENDER_HOSTNAME else
    "http://localhost:8000",
).rstrip("/")


# ---------------------------------------------------------
# Logging
# ---------------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": os.getenv("DJANGO_LOG_LEVEL", "INFO"),
    },
}
