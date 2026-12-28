import requests

from django.conf import settings

from .base import (
    PaymentRequestResult,
    PaymentVerificationResult,
)


class ZarinpalGateway:
    REQUEST_TIMEOUT = 15

    def __init__(self):
        self.merchant_id = settings.ZARINPAL_MERCHANT_ID
        self.sandbox = settings.ZARINPAL_SANDBOX

        if self.sandbox:
            self.api_base = "https://sandbox.zarinpal.com/pg/v4"
            self.payment_base = "https://sandbox.zarinpal.com/pg/StartPay"
        else:
            self.api_base = "https://api.zarinpal.com/pg/v4"
            self.payment_base = "https://www.zarinpal.com/pg/StartPay"

    def _post(self, endpoint, payload):
        """Make a bounded-timeout request to Zarinpal."""

        response = requests.post(
            f"{self.api_base}{endpoint}",
            json=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            timeout=self.REQUEST_TIMEOUT,
        )

        response.raise_for_status()
        return response.json()

    def request_payment(
        self,
        *,
        amount_rial,
        callback_url,
        description,
        mobile="",
        email="",
    ):
        if not self.merchant_id:
            return PaymentRequestResult(
                success=False,
                error_code="missing_merchant_id",
                error_message="شناسه پذیرنده زرین‌پال تنظیم نشده است.",
            )

        if amount_rial < 1000:
            return PaymentRequestResult(
                success=False,
                error_code="invalid_amount",
                error_message="مبلغ پرداخت کمتر از حداقل مجاز است.",
            )

        metadata = {}

        if mobile:
            metadata["mobile"] = mobile

        if email:
            metadata["email"] = email

        payload = {
            "merchant_id": self.merchant_id,
            "amount": amount_rial,
            "callback_url": callback_url,
            "description": description[:255],
        }

        if metadata:
            payload["metadata"] = metadata

        try:
            result = self._post(
                "/payment/request.json",
                payload,
            )
        except (requests.RequestException, ValueError):
            return PaymentRequestResult(
                success=False,
                error_code="gateway_connection_error",
                error_message="ارتباط با درگاه پرداخت برقرار نشد.",
            )

        data = result.get("data") or {}
        errors = result.get("errors") or {}

        if data.get("code") != 100 or not data.get("authority"):
            return PaymentRequestResult(
                success=False,
                error_code=str(errors.get("code") or data.get("code") or ""),
                error_message=str(
                    errors.get("message") or data.get("message") or
                    "درگاه نتوانست درخواست پرداخت را ایجاد کند."
                ),
                raw_response=result,
            )

        authority = str(data["authority"])

        return PaymentRequestResult(
            success=True,
            authority=authority,
            redirect_url=f"{self.payment_base}/{authority}",
            raw_response=result,
        )

    def verify_payment(self, *, authority, amount_rial):
        if not self.merchant_id:
            return PaymentVerificationResult(
                success=False,
                error_code="missing_merchant_id",
                error_message="شناسه پذیرنده زرین‌پال تنظیم نشده است.",
            )

        try:
            result = self._post(
                "/payment/verify.json",
                {
                    "merchant_id": self.merchant_id,
                    "amount": amount_rial,
                    "authority": authority,
                },
            )
        except (requests.RequestException, ValueError):
            return PaymentVerificationResult(
                success=False,
                error_code="gateway_connection_error",
                error_message="امکان تأیید پرداخت از درگاه وجود ندارد.",
            )

        data = result.get("data") or {}
        errors = result.get("errors") or {}

        code = data.get("code")

        if code not in (100, 101):
            return PaymentVerificationResult(
                success=False,
                error_code=str(errors.get("code") or code or ""),
                error_message=str(
                    errors.get("message") or data.get("message") or
                    "پرداخت توسط درگاه تأیید نشد."
                ),
                raw_response=result,
            )

        return PaymentVerificationResult(
            success=True,
            already_verified=(code == 101),
            reference_id=str(data.get("ref_id") or ""),
            card_pan=str(data.get("card_pan") or ""),
            raw_response=result,
        )