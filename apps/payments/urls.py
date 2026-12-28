from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path(
        "start/<str:order_number>/",
        views.start_payment,
        name="start",
    ),
    path(
        "zarinpal/callback/",
        views.zarinpal_callback,
        name="zarinpal_callback",
    ),
    path(
        "result/<int:payment_id>/",
        views.payment_result,
        name="result",
    ),
]