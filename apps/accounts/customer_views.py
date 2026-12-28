from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.address_forms import (
    CustomerAddressForm,
    CustomerProfileForm,
)
from apps.accounts.models import CustomerAddress


@login_required
def customer_profile(request):
    """Display and update the logged-in customer's profile."""

    if request.method == "POST":
        form = CustomerProfileForm(request.POST)

        if form.is_valid():
            request.user.display_name = form.cleaned_data["display_name"]
            request.user.first_name = form.cleaned_data["first_name"]
            request.user.last_name = form.cleaned_data["last_name"]

            request.user.save(
                update_fields=[
                    "display_name",
                    "first_name",
                    "last_name",
                ]
            )

            messages.success(request, "اطلاعات حساب شما ذخیره شد.")
            return redirect("accounts:profile")

    else:
        form = CustomerProfileForm(
            initial={
                "display_name": request.user.display_name,
                "first_name": request.user.first_name,
                "last_name": request.user.last_name,
            }
        )

    return render(
        request,
        "accounts/profile.html",
        {"form": form},
    )


@login_required
def address_list(request):
    """Show only addresses owned by the logged-in customer."""

    addresses = CustomerAddress.objects.filter(
        user=request.user
    )

    return render(
        request,
        "accounts/address_list.html",
        {"addresses": addresses},
    )


@login_required
def address_create(request):
    """Create a new address for the logged-in customer."""

    if request.method == "POST":
        form = CustomerAddressForm(request.POST)

        if form.is_valid():
            try:
                with transaction.atomic():
                    address = form.save(commit=False)
                    address.user = request.user

                    # The first saved address becomes the default.
                    has_default = CustomerAddress.objects.filter(
                        user=request.user,
                        is_default=True,
                    ).exists()

                    address.is_default = not has_default
                    address.save()

                messages.success(request, "نشانی جدید ذخیره شد.")
                return redirect("accounts:address_list")

            except IntegrityError:
                form.add_error(
                    None,
                    "ذخیره نشانی انجام نشد. دوباره تلاش کنید.",
                )

    else:
        form = CustomerAddressForm()

    return render(
        request,
        "accounts/address_form.html",
        {
            "form": form,
            "page_title": "افزودن نشانی",
        },
    )


@login_required
def address_edit(request, address_id):
    """Edit an address only if it belongs to the current customer."""

    address = get_object_or_404(
        CustomerAddress,
        pk=address_id,
        user=request.user,
    )

    if request.method == "POST":
        form = CustomerAddressForm(
            request.POST,
            instance=address,
        )

        if form.is_valid():
            form.save()

            messages.success(request, "نشانی ویرایش شد.")
            return redirect("accounts:address_list")

    else:
        form = CustomerAddressForm(instance=address)

    return render(
        request,
        "accounts/address_form.html",
        {
            "form": form,
            "page_title": "ویرایش نشانی",
        },
    )


@login_required
@require_POST
def address_delete(request, address_id):
    """Delete an address and select a replacement default if needed."""

    with transaction.atomic():
        address = get_object_or_404(
            CustomerAddress.objects.select_for_update(),
            pk=address_id,
            user=request.user,
        )

        was_default = address.is_default
        address.delete()

        if was_default:
            replacement = (
                CustomerAddress.objects.filter(user=request.user)
                .order_by("-created_at")
                .first()
            )

            if replacement:
                replacement.is_default = True
                replacement.save(update_fields=["is_default"])

    messages.success(request, "نشانی حذف شد.")
    return redirect("accounts:address_list")


@login_required
@require_POST
def address_set_default(request, address_id):
    """Make one of the customer's own addresses the default."""

    try:
        with transaction.atomic():
            address = get_object_or_404(
                CustomerAddress,
                pk=address_id,
                user=request.user,
            )

            # SQLite serializes writes; keep this transaction short.
            CustomerAddress.objects.filter(
                user=request.user,
                is_default=True,
            ).exclude(pk=address.pk).update(is_default=False)

            CustomerAddress.objects.filter(
                pk=address.pk,
                user=request.user,
            ).update(is_default=True)

    except IntegrityError:
        messages.error(
            request,
            "تغییر نشانی پیش‌فرض انجام نشد. دوباره تلاش کنید.",
        )
        return redirect("accounts:address_list")

    messages.success(request, "نشانی پیش‌فرض تغییر کرد.")
    return redirect("accounts:address_list")