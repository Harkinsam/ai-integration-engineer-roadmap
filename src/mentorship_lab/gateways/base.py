"""Base payment gateway abstraction using Python Protocol."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Protocol
import httpx


@dataclass
class PaymentInitRequest:
    """Request for initializing a payment."""

    tx_ref: str
    amount: int  # in kobo
    currency: str = "NGN"
    customer_email: str = ""
    customer_name: str = ""
    customer_phone: str = ""
    redirect_url: str | None = None
    meta: dict[str, Any] | None = None


@dataclass
class PaymentInitResponse:
    """Response from payment initialization."""

    payment_url: str
    tx_ref: str
    gateway_ref: str | None = None
    raw_response: dict[str, Any] | None = None


@dataclass
class PaymentVerifyResponse:
    """Response from payment verification."""

    status: str  # successful, failed, pending, cancelled, refunded
    amount: int
    currency: str
    tx_ref: str
    gateway_ref: str | None = None
    customer_email: str | None = None
    customer_name: str | None = None
    customer_phone: str | None = None
    paid_at: str | None = None
    meta: dict[str, Any] | None = None
    raw_response: dict[str, Any] | None = None


class PaymentGateway(Protocol):
    """Protocol for payment gateway implementations."""

    async def initialize_payment(self, request: PaymentInitRequest) -> PaymentInitResponse:
        """Initialize a payment and return payment URL."""
        ...

    async def verify_payment(self, reference: str) -> PaymentVerifyResponse:
        """Verify a payment by reference."""
        ...

    async def verify_webhook(self, payload: dict[str, Any], signature: str | None = None) -> bool:
        """Verify webhook signature."""
        ...

    async def close(self) -> None:
        """Close any connections."""
        ...


class BasePaymentGateway(ABC):
    """Abstract base class for payment gateways."""

    def __init__(self, secret_key: str, base_url: str = "https://api.flutterwave.com/v3"):
        self.secret_key = secret_key
        self.base_url = base_url.rstrip("/")
        self._client: httpx.AsyncClient | None = None

    @property
    def client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                headers={
                    "Authorization": f"Bearer {self.secret_key}",
                    "Content-Type": "application/json",
                },
                timeout=30.0,
            )
        return self._client

    @abstractmethod
    async def initialize_payment(self, request: PaymentInitRequest) -> PaymentInitResponse:
        """Initialize a payment and return payment URL."""
        pass

    @abstractmethod
    async def verify_payment(self, reference: str) -> PaymentVerifyResponse:
        """Verify a payment by reference."""
        pass

    @abstractmethod
    async def verify_webhook(self, payload: dict[str, Any], signature: str | None = None) -> bool:
        """Verify webhook signature."""
        pass

    async def close(self) -> None:
        """Close HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None

    def _build_headers(self) -> dict[str, str]:
        """Build request headers."""
        return {
            "Authorization": f"Bearer {self.secret_key}",
            "Content-Type": "application/json",
        }