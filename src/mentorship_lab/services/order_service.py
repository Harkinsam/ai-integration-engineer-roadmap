"""Order service - business logic for order operations."""

import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from mentorship_lab.models.cart import Cart, CartItem
from mentorship_lab.models.payment import (
    Fulfillment,
    FulfillmentStatus,
    Order,
    OrderItem,
    OrderStatus,
    PaymentTransaction,
    PaymentStatus,
)

if TYPE_CHECKING:
    from mentorship_lab.services.email_service import EmailService

logger = logging.getLogger(__name__)


class OrderService:
    """Service for order operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    def _generate_order_number(self) -> str:
        """Generate unique order number."""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d")
        unique = uuid.uuid4().hex[:6].upper()
        return f"ORD-{timestamp}-{unique}"

    async def create_order_from_payment(self, payment_tx_id: int) -> Order:
        """Create order from successful payment transaction.

        Args:
            payment_tx_id: Payment transaction ID

        Returns:
            Created Order

        Raises:
            ValueError: If payment not found or not successful
        """
        # Get payment transaction with cart
        stmt = select(PaymentTransaction).where(PaymentTransaction.id == payment_tx_id)
        result = await self.session.execute(stmt)
        payment_tx = result.scalar_one_or_none()

        if not payment_tx:
            raise ValueError(f"Payment transaction {payment_tx_id} not found")

        if payment_tx.status != PaymentStatus.SUCCESSFUL:
            raise ValueError(f"Payment not successful: {payment_tx.status}")

        if not payment_tx.cart_id:
            raise ValueError("Payment transaction has no associated cart")

        # Get cart with items and products
        stmt = (
            select(Cart)
            .where(Cart.id == payment_tx.cart_id)
            .options(selectinload(Cart.items).selectinload(CartItem.product))
        )
        result = await self.session.execute(stmt)
        cart = result.scalar_one_or_none()

        if not cart:
            raise ValueError(f"Cart {payment_tx.cart_id} not found")

        if not cart.items:
            raise ValueError("Cart is empty")

        # Create order
        order = Order(
            order_number=self._generate_order_number(),
            user_id=payment_tx.customer_email or cart.user_id,
            customer_email=payment_tx.customer_email,
            customer_name=payment_tx.customer_name,
            customer_phone=payment_tx.customer_phone,
            total_amount=payment_tx.amount,
            subtotal=payment_tx.amount,
            total=payment_tx.amount,
            currency=payment_tx.currency,
            status=OrderStatus.CONFIRMED,
            payment_tx_id=payment_tx.id,
        )

        self.session.add(order)
        await self.session.flush()

        # Create order items from cart items
        for cart_item in cart.items:
            order_item = OrderItem(
                order_id=order.id,
                product_id=cart_item.product_id,
                product_title=cart_item.product.title if cart_item.product else "Unknown Product",
                product_category=cart_item.product.category if cart_item.product else None,
                quantity=cart_item.quantity,
                unit_price=cart_item.price,
                total_price=cart_item.price * cart_item.quantity,
            )
            self.session.add(order_item)

        # Create fulfillment record
        fulfillment = Fulfillment(
            order_id=order.id,
            status=FulfillmentStatus.PENDING,
        )
        self.session.add(fulfillment)

        # Deactivate cart
        cart.is_active = False

        await self.session.commit()
        await self.session.refresh(order)

        # Load relationships for return
        await self.session.refresh(order, ["items", "fulfillment", "payment_transaction"])

        logger.info(f"Order created: {order.order_number} from payment {payment_tx.tx_ref}")

        # Send confirmation email (placeholder)
        await self._send_order_confirmation(order)

        return order

    async def get_order(self, order_id: int) -> Order | None:
        """Get order by ID with items, fulfillment, and payment."""
        stmt = (
            select(Order)
            .where(Order.id == order_id)
            .options(
                selectinload(Order.items),
                selectinload(Order.fulfillment),
                selectinload(Order.payment_transaction)
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_order_by_number(self, order_number: str) -> Order | None:
        """Get order by order number."""
        stmt = (
            select(Order)
            .where(Order.order_number == order_number)
            .options(
                selectinload(Order.items),
                selectinload(Order.fulfillment),
                selectinload(Order.payment_transaction)
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_orders(
        self, user_id: str, page: int = 1, page_size: int = 20
    ) -> tuple[list[Order], int]:
        """Get paginated orders for a user."""
        from sqlalchemy import func

        # Count total
        count_stmt = select(func.count(Order.id)).where(Order.user_id == user_id)
        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar() or 0

        # Get orders
        stmt = (
            select(Order)
            .where(Order.user_id == user_id)
            .options(
                selectinload(Order.items),
                selectinload(Order.fulfillment),
                selectinload(Order.payment_transaction)
            )
            .order_by(Order.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self.session.execute(stmt)
        orders = list(result.scalars().all())

        return orders, total

    async def update_order_status(self, order_id: int, status: OrderStatus) -> Order | None:
        """Update order status."""
        order = await self.get_order(order_id)
        if not order:
            return None

        old_status = order.status
        order.status = status

        # Update timestamps based on status
        now = datetime.now(timezone.utc)
        if status == OrderStatus.SHIPPED:
            order.shipped_at = now
        elif status == OrderStatus.DELIVERED:
            order.delivered_at = now
        elif status == OrderStatus.CANCELLED:
            order.cancelled_at = now

        await self.session.commit()
        await self.session.refresh(order)

        logger.info(f"Order {order.order_number} status updated: {old_status} -> {status}")

        return order

    async def update_fulfillment(
        self,
        order_id: int,
        tracking_number: str | None = None,
        carrier: str | None = None,
        status: FulfillmentStatus | None = None,
        notes: str | None = None,
    ) -> Fulfillment | None:
        """Update fulfillment details."""
        order = await self.get_order(order_id)
        if not order or not order.fulfillment:
            return None

        fulfillment = order.fulfillment

        if tracking_number is not None:
            fulfillment.tracking_number = tracking_number
        if carrier is not None:
            fulfillment.carrier = carrier
        if status is not None:
            fulfillment.status = status
            if status == FulfillmentStatus.SHIPPED:
                fulfillment.shipped_at = datetime.now(timezone.utc)
            elif status == FulfillmentStatus.DELIVERED:
                fulfillment.delivered_at = datetime.now(timezone.utc)
        if notes is not None:
            fulfillment.notes = notes

        await self.session.commit()
        await self.session.refresh(fulfillment)

        logger.info(f"Fulfillment updated for order {order.order_number}")

        return fulfillment

    async def _send_order_confirmation(self, order: Order) -> None:
        """Send order confirmation email in background (non-blocking)."""
        # Run in background to not block order creation response
        asyncio.create_task(self._send_order_confirmation_bg(order))

    async def _send_order_confirmation_bg(self, order: Order) -> None:
        """Background task to send order confirmation email."""
        try:
            # Import here to avoid circular import
            from mentorship_lab.services.email_service import email_service

            await email_service.send_order_confirmation(order)
        except Exception as e:
            logger.error(f"Background email send failed for order {order.order_number}: {e}")


class EmailService:
    """Email service placeholder for sending notifications.

    In production, integrate with:
    - SendGrid
    - Mailgun
    - AWS SES
    - Postmark
    - Or any SMTP provider
    """

    async def send_order_confirmation(self, order: Order) -> None:
        """Send order confirmation email.

        Args:
            order: Order to send confirmation for
        """
        # TODO: Implement actual email sending
        logger.info(
            f"EMAIL PLACEHOLDER: Order confirmation sent to {order.customer_email}\n"
            f"  Order: {order.order_number}\n"
            f"  Total: {order.total / 100:.2f} {order.currency}\n"
            f"  Items: {len(order.items)}"
        )

    async def send_fulfillment_notification(self, fulfillment: Fulfillment, order: Order) -> None:
        """Send fulfillment notification email."""
        logger.info(
            f"EMAIL PLACEHOLDER: Fulfillment notification sent to {order.customer_email}\n"
            f"  Order: {order.order_number}\n"
            f"  Tracking: {fulfillment.tracking_number}\n"
            f"  Carrier: {fulfillment.carrier}\n"
            f"  Status: {fulfillment.status}"
        )

    async def send_payment_failed(self, payment_tx: PaymentTransaction) -> None:
        """Send payment failed notification."""
        logger.info(
            f"EMAIL PLACEHOLDER: Payment failed notification to {payment_tx.customer_email}\n"
            f"  Transaction: {payment_tx.tx_ref}\n"
            f"  Amount: {payment_tx.amount:.2f} {payment_tx.currency}"
        )