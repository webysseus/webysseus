from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from django.contrib.auth import authenticate as auth_authenticate
from django.contrib.auth import login as auth_login

from .forms import EmailPasswordLoginForm, RegistrationForm

from .forms import PhoneOTPRequestForm, PhoneOTPVerifyForm
from .otp import (
    OTPDeliveryError,
    OTPRateLimitError,
    request_phone_otp as issue_phone_otp,
)
from .services import verify_phone_otp_and_get_user

from .email_security import send_verification_email
from .email_security_forms import VerifiedEmailPasswordLoginForm
from .forms import RegistrationForm


PENDING_PHONE_SESSION_KEY = "webysseus_pending_phone_otp"


@require_http_methods(["GET", "POST"])
def phone_login(request):

    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    form = PhoneOTPRequestForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        phone_number = form.cleaned_data["phone_number"]

        try:
            issue_phone_otp(phone_number)

        except OTPRateLimitError:
            messages.error(
                request,
                "تعداد درخواست‌ها بیش از حد مجاز است. کمی بعد دوباره تلاش کنید.",
            )

        except OTPDeliveryError:
            messages.error(
                request,
                "ارسال کد تأیید ناموفق بود. لطفاً بعداً دوباره تلاش کنید.",
            )

        else:
            request.session[PENDING_PHONE_SESSION_KEY] = phone_number

            request.session.set_expiry(600)

            messages.success(
                request,
                "کد تأیید ارسال شد.",
            )

            return redirect("accounts:verify_phone")

    return render(
        request,
        "accounts/phone_login.html",
        {"form": form},
    )


@require_http_methods(["GET", "POST"])
def verify_phone(request):

    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    phone_number = request.session.get(
        PENDING_PHONE_SESSION_KEY
    )

    if not phone_number:
        messages.info(
            request,
            "ابتدا شماره موبایل خود را وارد کنید.",
        )
        return redirect("accounts:phone_login")

    form = PhoneOTPVerifyForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        result = verify_phone_otp_and_get_user(
            phone_number,
            form.cleaned_data["code"],
        )

        if result is None:
            messages.error(
                request,
                "کد تأیید نامعتبر است، منقضی شده یا قابل استفاده نیست.",
            )
        else:
            user, created = result

            request.session.pop(
                PENDING_PHONE_SESSION_KEY,
                None,
            )

            login(
                request,
                user,
                backend=(
                    "apps.accounts.backends.EmailOrPhoneBackend"
                ),
            )

            if created:
                messages.success(
                    request,
                    "حساب کاربری شما با موفقیت ایجاد شد.",
                )
            else:
                messages.success(
                    request,
                    "با موفقیت وارد حساب خود شدید.",
                )

            return redirect(settings.LOGIN_REDIRECT_URL)

    return render(
        request,
        "accounts/verify_phone.html",
        {
            "form": form,
            "phone_number": phone_number,
        },
    )


@login_required
def dashboard(request):

    return render(
        request,
        "accounts/dashboard.html",
    )


def email_login(request):

    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    form = VerifiedEmailPasswordLoginForm(
        request=request,
        data=request.POST or None,
    )

    if request.method == "POST" and form.is_valid():
        user = form.get_user()

        auth_login(request, user)

        messages.success(
            request,
            "با موفقیت وارد حساب خود شدید.",
        )

        return redirect(settings.LOGIN_REDIRECT_URL)

    return render(
        request,
        "accounts/email_login.html",
        {"form": form},
    )


def register(request):

    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    form = RegistrationForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        user = form.save()

        try:
            send_verification_email(user)

            messages.success(
                request,
                "حساب شما ایجاد شد. لینک تأیید به ایمیلتان ارسال شد.",
            )

        except Exception:
            messages.warning(
                request,
                "حساب ایجاد شد، اما ارسال ایمیل ناموفق بود. "
                "لطفاً دوباره درخواست ارسال ایمیل کنید.",
            )

        return redirect("accounts:verification_pending")

    return render(
        request,
        "accounts/register.html",
        {"form": form},
    )