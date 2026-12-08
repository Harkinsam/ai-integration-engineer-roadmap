"""Flutterwave payment gateway implementation."""

import hashlib
import hmac
import json
import logging
from datetime import datetime, timezone
from typing import Any

import httpx

from mentorship_lab.config import settings
from mentorship_lab.gateways.base import (
    BasePaymentGateway,
    PaymentGateway,
    PaymentInitRequest,
    PaymentInitResponse,
    PaymentVerifyResponse,
)

logger = logging.getLogger(__name__)


class FlutterwaveGateway(BasePaymentGateway):
    """Flutterwave payment gateway implementation."""

    def __init__(
        self,
        secret_key: str,
        base_url: str = "https://api.flutterwave.com/v3",
        public_key: str | None = None,
        encryption_key: str | None = None,
    ):
        super().__init__(secret_key, base_url)
        self.public_key = public_key
        self.encryption_key = encryption_key

    async def initialize_payment(self, request: PaymentInitRequest) -> PaymentInitResponse:
        """Initialize a Flutterwave payment.

        Args:
            request: Payment initialization request

        Returns:
            PaymentInitResponse with payment URL and reference

        Raises:
            httpx.HTTPError: If API call fails
        """
        payload = {
            "tx_ref": request.tx_ref,
            "amount": str(request.amount),
            "currency": request.currency,
            "redirect_url": request.redirect_url,
            "webhook_url": settings.flutterwave_webhook_url,
            "customer": {
                "email": request.customer_email,
                "name": request.customer_name,
                "phone_number": request.customer_phone,
            },
            "customizations": {
                "title": "Mentorship Lab",
                "description": "Payment for your order",
                "logo": "",
            },
            "meta": request.meta or {},
        }

        url = f"{self.base_url}/payments"
        headers = {
            "Authorization": f"Bearer {self.secret_key}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        if data.get("status") != "success":
            raise ValueError(f"Flutterwave payment initialization failed: {data.get('message')}")

        payment_data = data["data"]
        payment_url = payment_data.get("link") or payment_data.get("checkout_url")

        if not payment_url:
            raise ValueError("No payment URL returned from Flutterwave")

        return PaymentInitResponse(
            payment_url=payment_url,
            tx_ref=request.tx_ref,
            gateway_ref=payment_data.get("id"),
            raw_response=data,
        )

    async def verify_payment(self, reference: str) -> PaymentVerifyResponse:
        """Verify a Flutterwave payment by transaction reference.

        Args:
            reference: Transaction reference (tx_ref)

        Returns:
            PaymentVerifyResponse with verification result

        Raises:
            ValueError: If transaction not found, invalid credentials, or gateway error
            httpx.RequestError: If network error occurs
        """
        url = f"{self.base_url}/transactions/verify_by_reference"
        params = {"tx_ref": reference}
        headers = {
            "Authorization": f"Bearer {self.secret_key}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.get(url, params=params, headers=headers)
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                status_code = e.response.status_code
                if status_code == 404:
                    raise ValueError(f"Transaction {reference} not found on Flutterwave")
                elif status_code in (401, 403):
                    raise ValueError("Invalid Flutterwave credentials")
                elif status_code >= 500:
                    raise ValueError("Flutterwave service unavailable")
                else:
                    raise ValueError(f"Flutterwave verification failed: {e.response.text}")
            except httpx.RequestError as e:
                raise ValueError(f"Network error verifying payment: {str(e)}")

            data = response.json()

        if data.get("status") != "success":
            raise ValueError(f"Flutterwave verification failed: {data.get('message')}")

        tx_data = data["data"][0] if isinstance(data["data"], list) else data["data"]

        status = tx_data.get("status", "").lower()
        # Normalize status
        if status == "successful":
            status = "successful"
        elif status in ("failed", "cancelled", "expired"):
            status = "failed"
        else:
            status = "pending"

        return PaymentVerifyResponse(
            status=status,
            amount=tx_data.get("amount", 0),
            currency=tx_data.get("currency", "NGN"),
            tx_ref=tx_data.get("tx_ref", reference),
            gateway_ref=tx_data.get("flw_ref") or tx_data.get("id"),
            customer_email=tx_data.get("customer", {}).get("email"),
            customer_name=tx_data.get("customer", {}).get("name"),
            customer_phone=tx_data.get("customer", {}).get("phone_number"),
            paid_at=tx_data.get("created_at"),
            meta=tx_data.get("meta"),
            raw_response=data,
        )

    async def verify_webhook(self, payload: dict[str, Any], signature: str | None = None) -> bool:
        """Verify Flutterwave webhook signature.

        Args:
            payload: Webhook payload
            signature: Webhook signature from header (verif-hash)

        Returns:
            True if signature is valid, False otherwise
        """
        webhook_secret = self.encryption_key  # Using encryption key as webhook hash
        if not webhook_secret or not signature:
            logger.warning("Missing webhook secret or signature")
            return False

        # Calculate expected signature
        payload_str = json.dumps(payload, separators=(",", ":"))
        expected_signature = hmac.new(
            webhook_secret.encode("utf-8"),
            payload_str.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        # Constant-time comparison
        return hmac.compare_digest(expected_signature, signature)