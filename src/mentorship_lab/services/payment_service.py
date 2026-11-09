"""Payment service for handling payment operations."""

import json
import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from mentorship_lab.config import settings
from mentorship_lab.gateways.base import PaymentInitRequest as GatewayInitRequest
from mentorship_lab.gateways.flutterwave import FlutterwaveGateway
from mentorship_lab.models import Cart, PaymentTransaction, CartItem
from mentorship_lab.models.payment import PaymentStatus, Order
from mentorship_lab.services.order_service import OrderService
from mentorship_lab.schemas.payment import PaymentInitRequest, PaymentInitResponse, PaymentVerifyResponse

logger = logging.getLogger(__name__)


class PaymentService:
    """Service for payment operations."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self._gateway: FlutterwaveGateway | None = None

    @property
    def gateway(self) -> FlutterwaveGateway:
        """Get or create Flutterwave gateway."""
        if self._gateway is None:
            from mentorship_lab.config import settings
            self._gateway = FlutterwaveGateway(secret_key=settings.flutterwave_secret_key)
        return self._gateway

    def _generate_tx_ref(self) -> str:
        """Generate unique transaction reference."""
        return f"TXN-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:8].upper()}"

    async def initiate_payment(self, request: PaymentInitRequest) -> PaymentInitResponse:
        """Initiate a payment for a cart.

        Args:
            request: Payment initialization request

        Returns:
            PaymentInitResponse with payment URL and transaction reference

        Raises:
            ValueError: If cart not found, empty, or invalid
        """
        # Get cart with items and products
        stmt = (
            select(Cart)
            .where(Cart.id == request.cart_id)
            .options(selectinload(Cart.items).selectinload(CartItem.product))
        )
        result = await self.session.execute(stmt)
        cart = result.scalar_one_or_none()
        if not cart:
            raise ValueError(f"Cart {request.cart_id} not found")

        if not cart.is_active:
            raise ValueError("Cart is no longer active")

        if not cart.items:
            raise ValueError("Cart is empty")

        # Calculate total in naira (prices are stored in naira)
        total_naira = sum(item.price * item.quantity for item in cart.items)
        total_kobo = total_naira * 100

        # Generate transaction reference
        tx_ref = self._generate_tx_ref()

        # Create payment transaction record (store naira)
        payment_tx = PaymentTransaction(
            tx_ref=tx_ref,
            gateway="flutterwave",
            amount=total_naira,
            currency="NGN",
            status=PaymentStatus.PENDING,
            customer_email=request.customer_email,
            customer_name=request.customer_name,
            customer_phone=request.customer_phone,
            user_id=request.customer_email,
            cart_id=cart.id,
            meta_info=json.dumps(request.metadata) if request.metadata else None,
        )
        self.session.add(payment_tx)
        await self.session.flush()

        # Preserve session_id for seamless redirect back to chat
        session_id_to_redirect = (
            (request.metadata or {}).get("session_id")
            or cart.user_id
            or request.customer_email
        )

        # Build redirect URL - use settings or fallback
        callback_base = settings.flutterwave_callback_url or f"{settings.app_base_url}/payments/callback"
        sep = "&" if "?" in callback_base else "?"
        redirect_url = f"{callback_base}{sep}tx_ref={tx_ref}&session_id={session_id_to_redirect}"


        # Initialize payment with gateway
        gateway_request = GatewayInitRequest(
            tx_ref=tx_ref,
            amount=total_naira,
            customer_email=request.customer_email,
            customer_name=request.customer_name,
            customer_phone=request.customer_phone,
            redirect_url=redirect_url,
            meta={
                "cart_id": cart.id,
                "user_id": cart.user_id,
                **(request.metadata or {}),
            },
        )

        try:
            gateway_response = await self.gateway.initialize_payment(gateway_request)

            # Update payment transaction with gateway response
            payment_tx.gateway_ref = gateway_response.gateway_ref
            payment_tx.gateway_tx_ref = gateway_response.gateway_ref
            payment_tx.gateway_transaction_id = gateway_response.gateway_ref
            payment_tx.payment_link = gateway_response.payment_url
            payment_tx.status = PaymentStatus.INITIATED

            await self.session.commit()
            await self.session.refresh(payment_tx)

            logger.info(f"Payment initiated: {tx_ref} for cart {cart.id}, amount: {total_kobo} kobo")

            return PaymentInitResponse(
                payment_url=gateway_response.payment_url,
                tx_ref=tx_ref,
                payment_id=payment_tx.id,
            )

        except Exception as e:
            # Update payment transaction with error
            payment_tx.status = PaymentStatus.FAILED
            payment_tx.error_message = str(e)
            await self.session.commit()
            await self.session.refresh(payment_tx)

            logger.error(f"Payment initiation failed for {tx_ref}: {e}")
            raise

    async def verify_payment(self, tx_ref: str) -> PaymentVerifyResponse:
        """Verify a payment by transaction reference.

        Args:
            tx_ref: Transaction reference

        Returns:
            PaymentVerifyResponse with verification result
        """
        # Get payment transaction
        stmt = select(PaymentTransaction).where(PaymentTransaction.tx_ref == tx_ref)
        result = await self.session.execute(stmt)
        payment_tx = result.scalar_one_or_none()

        if not payment_tx:
            raise ValueError(f"Payment transaction {tx_ref} not found")

        # Verify with gateway
        gateway_response = await self.gateway.verify_payment(tx_ref)

        # Update payment transaction
        payment_tx.status = gateway_response.status.upper()
        payment_tx.gateway_ref = payment_tx.gateway_ref or gateway_response.gateway_ref
        payment_tx.gateway_response = str(gateway_response)

        if gateway_response.status.lower() == "successful":
            payment_tx.status = PaymentStatus.SUCCESSFUL
            payment_tx.paid_at = datetime.now(timezone.utc)
        elif gateway_response.status.lower() == "failed":
            payment_tx.status = PaymentStatus.FAILED
            payment_tx.failed_at = datetime.now(timezone.utc)
        elif gateway_response.status.lower() == "pending":
            payment_tx.status = PaymentStatus.PROCESSING

        await self.session.commit()

        # Create order if payment successful and not already created
        order_obj = None
        if gateway_response.status.lower() == "successful":
            # Check if order already exists for this payment
            existing_order = await self.session.execute(
                select(Order).where(Order.payment_tx_id == payment_tx.id)
            )
            order_obj = existing_order.scalar_one_or_none()
            if not order_obj:
                try:
                    order_service = OrderService(self.session)
                    order_obj = await order_service.create_order_from_payment(payment_tx.id)
                    logger.info(f"Order created for payment {tx_ref}: ID {order_obj.id}, {order_obj.order_number}")
                except ValueError as e:
                    logger.warning(f"Could not create order for payment {tx_ref}: {e}")

        return PaymentVerifyResponse(
            status=gateway_response.status,
            amount=gateway_response.amount,
            currency=gateway_response.currency,
            tx_ref=gateway_response.tx_ref,
            gateway_ref=gateway_response.gateway_ref or "",
            customer_email=gateway_response.customer_email,
            gateway_response=gateway_response.raw_response,
            paid_at=gateway_response.paid_at,
            order_id=order_obj.id if order_obj else None,
            order_number=order_obj.order_number if order_obj else None,
        )

    async def handle_webhook(self, payload: dict, signature: str | None) -> PaymentTransaction:
        """Handle Flutterwave webhook notification.

        Args:
            payload: Webhook payload
            signature: Webhook signature for verification

        Returns:
            Updated PaymentTransaction

        Raises:
            ValueError: If signature invalid or payload malformed
        """
        # Verify webhook signature
        if not await self.gateway.verify_webhook(payload, signature):
            logger.warning("Invalid webhook signature")
            raise ValueError("Invalid webhook signature")

        event = payload.get("event")
        data = payload.get("data", {})

        logger.info(f"Received webhook event: {event}")

        # Only process successful payment events
        if event not in ("charge.completed", "transfer.completed"):
            logger.info(f"Ignoring webhook event: {event}")
            return None

        tx_ref = data.get("tx_ref")
        if not tx_ref:
            raise ValueError("No tx_ref in webhook payload")

        # Get payment transaction
        stmt = select(PaymentTransaction).where(PaymentTransaction.tx_ref == tx_ref)
        result = await self.session.execute(stmt)
        payment_tx = result.scalar_one_or_none()

        if not payment_tx:
            logger.warning(f"Payment transaction not found for tx_ref: {tx_ref}")
            raise ValueError(f"Payment transaction {tx_ref} not found")

        # Verify with gateway to ensure consistency
        try:
            gateway_response = await self.gateway.verify_payment(tx_ref)
        except Exception as e:
            logger.error(f"Gateway verification failed for {tx_ref}: {e}")
            raise

        # Update payment transaction
        old_status = payment_tx.status
        payment_tx.status = gateway_response.status.upper()
        payment_tx.gateway_ref = payment_tx.gateway_ref or gateway_response.gateway_ref
        payment_tx.gateway_response = str(gateway_response)

        if gateway_response.status.lower() == "successful":
            payment_tx.status = PaymentStatus.SUCCESSFUL
            payment_tx.paid_at = datetime.now(timezone.utc)
        elif gateway_response.status.lower() == "failed":
            payment_tx.status = PaymentStatus.FAILED
            payment_tx.failed_at = datetime.now(timezone.utc)

        await self.session.commit()

        # Create order if payment successful and not already created
        if gateway_response.status.lower() == "successful":
            # Check if order already exists for this payment
            existing_order = await self.session.execute(
                select(Order).where(Order.payment_tx_id == payment_tx.id)
            )
            if not existing_order.scalar_one_or_none():
                try:
                    order_service = OrderService(self.session)
                    await order_service.create_order_from_payment(payment_tx.id)
                    logger.info(f"Order created for payment {tx_ref} via webhook")
                except ValueError as e:
                    logger.warning(f"Could not create order for payment {tx_ref}: {e}")

        logger.info(f"Payment {tx_ref} status updated: {old_status} -> {payment_tx.status}")

        return payment_tx

    async def get_payment(self, tx_ref: str) -> PaymentTransaction | None:
        """Get payment transaction by reference."""
        stmt = select(PaymentTransaction).where(PaymentTransaction.tx_ref == tx_ref)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_payments(self, user_id: str, page: int = 1, page_size: int = 20) -> tuple[list[PaymentTransaction], int]:
        """Get paginated payments for a user."""
        from sqlalchemy import func

        # Count total
        count_stmt = select(func.count(PaymentTransaction.id)).where(PaymentTransaction.user_id == user_id)
        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar() or 0

        # Get payments
        stmt = (
            select(PaymentTransaction)
            .where(PaymentTransaction.user_id == user_id)
            .order_by(PaymentTransaction.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self.session.execute(stmt)
        payments = list(result.scalars().all())

        return payments, total