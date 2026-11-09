"""Email service placeholder - for sending order confirmations, etc."""

import logging

logger = logging.getLogger(__name__)


class EmailService:
    """Placeholder email service for order notifications.

    In production, integrate with:
    - SendGrid
    - Mailgun
    - AWS SES
    - Postmark
    - Or any SMTP provider
    """

    def __init__(self):
        self.enabled = False  # Set to True when email service is configured

    async def send_order_confirmation(self, order) -> bool:
        """Send order confirmation email to customer.

        Args:
            order: Order object with items, customer_email, etc.

        Returns:
            True if email sent (or logged), False on error
        """
        try:
            # TODO: Implement actual email sending
            # Example with SendGrid:
            # import sendgrid
            # sg = sendgrid.SendGridAPIClient(api_key=settings.sendgrid_api_key)
            # message = Mail(...)
            # sg.send(message)

            logger.info(
                f"EMAIL: Order confirmation sent to {order.customer_email}\n"
                f"  Order: {order.order_number}\n"
                f"  Total: ₦{order.total_amount / 100:,.2f}\n"
                f"  Items: {len(order.items)}"
            )

            # Log email content for debugging
            email_content = self._build_order_confirmation_email(order)
            logger.debug(f"Email content:\n{email_content}")

            return True

        except Exception as e:
            logger.error(f"Failed to send order confirmation email: {e}")
            return False

    async def send_shipping_notification(self, order, tracking_number: str, carrier: str) -> bool:
        """Send shipping notification email.

        Args:
            order: Order object
            tracking_number: Tracking number
            carrier: Carrier name

        Returns:
            True if email sent, False on error
        """
        try:
            logger.info(
                f"EMAIL: Shipping notification sent to {order.customer_email}\n"
                f"  Order: {order.order_number}\n"
                f"  Tracking: {tracking_number} ({carrier})"
            )
            return True
        except Exception as e:
            logger.error(f"Failed to send shipping notification: {e}")
            return False

    async def send_delivery_confirmation(self, order) -> bool:
        """Send delivery confirmation email.

        Args:
            order: Order object

        Returns:
            True if email sent, False on error
        """
        try:
            logger.info(
                f"EMAIL: Delivery confirmation sent to {order.customer_email}\n"
                f"  Order: {order.order_number}"
            )
            return True
        except Exception as e:
            logger.error(f"Failed to send delivery confirmation: {e}")
            return False

    def _build_order_confirmation_email(self, order) -> str:
        """Build order confirmation email content."""
        lines = [
            f"Order Confirmation - {order.order_number}",
            "=" * 50,
            f"Dear Customer,",
            f"",
            f"Thank you for your order! Your order has been confirmed.",
            f"",
            f"Order Details:",
            f"  Order Number: {order.order_number}",
            f"  Date: {order.created_at.strftime('%Y-%m-%d %H:%M')}",
            f"  Status: {order.status}",
            f"",
            f"Items:",
        ]

        for item in order.items:
            lines.append(
                f"  {item.product_title or f'Product #{item.product_id}'} "
                f"x {item.quantity} @ ₦{item.unit_price / 100:,.2f} = ₦{item.total_price / 100:,.2f}"
            )

        lines.extend([
            f"",
            f"Total: ₦{order.total_amount / 100:,.2f}",
            f"",
            f"Shipping Address:",
            f"  {order.customer_name or 'N/A'}",
            f"  {order.shipping_address or 'N/A'}",
            f"",
            f"Thank you for shopping with us!",
            f"",
            f"If you have any questions, please contact support.",
        ])

        return "\n".join(lines)


# Singleton instance
email_service = EmailService()