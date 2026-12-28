from django.contrib import messages
from django.shortcuts import redirect, render

from .email_resend_forms import ResendVerificationForm
from .email_security import send_verification_email, verify_email_token
from .models import User


def verification_pending(request):

    return render(
        request,
        "accounts/verification_pending.html",
    )


def verify_email(request, token):

    success, user = verify_email_token(token)

    if not success:
        messages.error(
            request,
            "لینک تأیید نامعتبر یا منقضی شده است.",
        )
        return redirect("accounts:verification_pending")

    messages.success(
        request,
        "ایمیل شما با موفقیت تأیید شد. اکنون می‌توانید وارد شوید.",
    )

    return redirect("accounts:email_login")


def resend_verification_email(request):
    

    form = ResendVerificationForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"]

        user = User.objects.filter(
            email__iexact=email,
            email_verified=False,
        ).first()

        if user:
            try:
                send_verification_email(user)
            except Exception:
                pass

        messages.success(
            request,
            "اگر این آدرس متعلق به حساب تأییدنشده‌ای باشد، "
            "در صورت امکان لینک تأیید ارسال خواهد شد.",
        )

        return redirect("accounts:verification_pending")

    return render(
        request,
        "accounts/resend_verification.html",
        {"form": form},
    )