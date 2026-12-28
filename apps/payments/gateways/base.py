from dataclasses import dataclass
from typing import Protocol


@dataclass
class PaymentRequestResult:
    success: bool
    authority: str = ""
    redirect_url: str = ""
    error_code: str = ""
    error_message: str = ""
    raw_response: dict | None = None


@dataclass
class PaymentVerificationResult:
    success: bool
    already_verified: bool = False
    reference_id: str = ""
    card_pan: str = ""
    error_code: str = ""
    error_message: str = ""
    raw_response: dict | None = None


class PaymentGateway(Protocol):
    """Common interface implemented by every payment provider."""

    def request_payment(
        self,
        *,
        amount_rial: int,
        callback_url: str,
        description: str,
        mobile: str = "",
        email: str = "",
    ) -> PaymentRequestResult:
        ...

    def verify_payment(
        self,
        *,
        authority: str,
        amount_rial: int,
    ) -> PaymentVerificationResult:
        ...