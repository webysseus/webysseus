from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.utils.module_loading import import_string


def send_sms(phone_number: str, message: str) -> None:
    backend_path = getattr(settings, "SMS_BACKEND", None)

    if not backend_path:
        raise ImproperlyConfigured(
            "No SMS backend is configured. "
            "Configure SMS_BACKEND before sending messages."
        )

    backend_class = import_string(backend_path)

    backend = backend_class()

    backend.send(phone_number, message)