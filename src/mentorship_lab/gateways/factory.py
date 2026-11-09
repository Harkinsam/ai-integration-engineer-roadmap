"""Payment gateway factory for easy gateway switching."""

from mentorship_lab.config import settings
from mentorship_lab.gateways.base import BasePaymentGateway
from mentorship_lab.gateways.flutterwave import FlutterwaveGateway


class PaymentGatewayFactory:
    """Factory for creating payment gateway instances."""

    _instances: dict[str, BasePaymentGateway] = {}

    @classmethod
    def create_gateway(cls, gateway_name: str | None = None) -> BasePaymentGateway:
        """Create a payment gateway instance.

        Args:
            gateway_name: Name of gateway ('flutterwave', 'stripe', etc.)
                         Defaults to 'flutterwave'

        Returns:
            Payment gateway instance

        Raises:
            ValueError: If gateway name is not supported
        """
        name = (gateway_name or "flutterwave").lower()

        if name == "flutterwave":
            return FlutterwaveGateway(
                secret_key=settings.flutterwave_secret_key,
                base_url=settings.flutterwave_base_url,
            )

        # Future gateways can be added here
        # elif name == "stripe":
        #     return StripeGateway(secret_key=settings.stripe_secret_key)

        raise ValueError(f"Unsupported payment gateway: {name}")

    @classmethod
    def get_gateway(cls, gateway_name: str | None = None) -> BasePaymentGateway:
        """Get or create a gateway instance (singleton per gateway)."""
        name = (gateway_name or "flutterwave").lower()

        if name not in cls._instances:
            cls._instances[name] = cls.create_gateway(name)

        return cls._instances[name]

    @classmethod
    async def close_all(cls):
        """Close all gateway instances."""
        for gateway in cls._instances.values():
            if hasattr(gateway, "close"):
                await gateway.close()
        cls._instances.clear()


def get_payment_gateway(gateway_name: str | None = None) -> BasePaymentGateway:
    """Dependency injection function for FastAPI.

    Usage:
        @router.post("/payments/initiate")
        async def initiate_payment(
            gateway: BasePaymentGateway = Depends(get_payment_gateway)
        ):
            ...
    """
    return PaymentGatewayFactory.get_gateway(gateway_name)