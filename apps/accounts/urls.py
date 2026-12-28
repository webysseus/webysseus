from django.contrib.auth import views as auth_views
from django.urls import path

from apps.accounts import customer_views

from . import views
from . import email_security_views



app_name = "accounts"

urlpatterns = [
    # Phone OTP authentication.
    path("login/", views.phone_login, name="phone_login"),
    path("login/verify/", views.verify_phone, name="verify_phone"),

    # Email/password authentication.
    path("email-login/", views.email_login, name="email_login"),
    path("register/", views.register, name="register"),

    # Email verification.
    path(
        "email/verification-pending/",
        email_security_views.verification_pending,
        name="verification_pending",
    ),
    path(
        "email/verify/<str:token>/",
        email_security_views.verify_email,
        name="verify_email",
    ),
    path(
        "email/resend/",
        email_security_views.resend_verification_email,
        name="resend_verification_email",
    ),

    # Password recovery.
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="accounts/password_reset.html",
            email_template_name="accounts/password_reset_email.txt",
            subject_template_name="accounts/password_reset_subject.txt",
            success_url="/account/password-reset/done/",
        ),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="accounts/password_reset_done.html",
        ),
        name="password_reset_done",
    ),
    path(
        "password-reset/confirm/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="accounts/password_reset_confirm.html",
            success_url="/account/password-reset/complete/",
        ),
        name="password_reset_confirm",
    ),
    path(
        "password-reset/complete/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="accounts/password_reset_complete.html",
        ),
        name="password_reset_complete",
    ),

    # Customer dashboard.
    path("", views.dashboard, name="dashboard"),

    path("profile/", customer_views.customer_profile, name="profile"),

    path("addresses/", customer_views.address_list, name="address_list"),
    path("addresses/add/", customer_views.address_create, name="address_create"),
    path(
        "addresses/<int:address_id>/edit/",
        customer_views.address_edit,
        name="address_edit",
    ),
    path(
        "addresses/<int:address_id>/delete/",
        customer_views.address_delete,
        name="address_delete",
    ),
    path(
        "addresses/<int:address_id>/default/",
        customer_views.address_set_default,
        name="address_set_default",
    ),
]