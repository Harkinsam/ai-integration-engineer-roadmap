"""Cart service - business logic for cart operations."""


from sqlalchemy.ext.asyncio import AsyncSession

from mentorship_lab.models import Cart
from mentorship_lab.repositories import CartRepository, ProductRepository
from mentorship_lab.schemas.cart import (
    CartItemCreate,
    CartItemRead,
    CartItemUpdate,
    CartRead,
    CartSummary,
)
from mentorship_lab.schemas.payment import PaymentInitRequest, PaymentInitResponse


class CartService:
    """Business logic for cart operations."""

    def __init__(self, session: AsyncSession):
        self.repo = CartRepository(session)
        self.product_repo = ProductRepository(session)
        self.session = session

    async def get_or_create_cart(self, user_id: str) -> CartRead:
        """Get or create active cart for user."""
        cart = await self.repo.get_or_create_active(user_id)
        return await self._cart_to_read(cart)

    async def get_cart(self, user_id: str) -> CartRead | None:
        """Get active cart for user."""
        cart = await self.repo.get_active_by_user(user_id)
        if cart is None:
            return None
        return await self._cart_to_read(cart)

    async def add_item(self, user_id: str, data: CartItemCreate) -> CartRead:
        """Add item to cart."""
        # Verify product exists and get current price
        product = await self.product_repo.get_by_id(data.product_id)
        if not product:
            raise ValueError(f"Product with id {data.product_id} not found")
        if not product.in_stock:
            raise ValueError("Product is out of stock")

        cart = await self.repo.get_or_create_active(user_id)
        await self.repo.add_item(cart.id, data.product_id, data.quantity, product.price)
        return await self._cart_to_read(await self.repo.get_by_id(cart.id))

    async def update_item(
        self, user_id: str, product_id: int, data: CartItemUpdate
    ) -> CartRead | None:
        """Update item quantity in cart."""
        cart = await self.repo.get_active_by_user(user_id)
        if not cart:
            return None

        await self.repo.update_item_quantity(cart.id, product_id, data.quantity)
        cart = await self.repo.get_by_id(cart.id)
        return await self._cart_to_read(cart)

    async def remove_item(self, user_id: str, product_id: int) -> CartRead | None:
        """Remove item from cart."""
        cart = await self.repo.get_active_by_user(user_id)
        if not cart:
            return None

        await self.repo.remove_item(cart.id, product_id)
        cart = await self.repo.get_by_id(cart.id)
        return await self._cart_to_read(cart)

    async def clear_cart(self, user_id: str) -> CartRead | None:
        """Clear all items from cart."""
        cart = await self.repo.get_active_by_user(user_id)
        if not cart:
            return None

        await self.repo.clear_cart(cart.id)
        cart = await self.repo.get_by_id(cart.id)
        return await self._cart_to_read(cart)

    async def get_summary(self, user_id: str) -> CartSummary | None:
        """Get cart summary with total."""
        cart = await self.repo.get_active_by_user(user_id)
        if not cart:
            return None

        total = await self.repo.get_cart_total(cart.id)
        item_count = await self.repo.get_cart_item_count(cart.id)

        return CartSummary(
            cart_id=cart.id,
            user_id=cart.user_id,
            total=total,
            item_count=item_count,
            items=await self._cart_items_to_read(cart),
        )

    async def initiate_checkout(
        self,
        user_id: str,
        customer_email: str,
        customer_name: str | None = None,
        customer_phone: str | None = None,
    ) -> PaymentInitResponse:
        """Initiate checkout by creating payment transaction.

        Instead of just deactivating cart, this creates a payment
        and returns the payment URL for the user to complete payment.

        Args:
            user_id: User ID
            customer_email: Customer email for payment
            customer_name: Optional customer name
            customer_phone: Optional customer phone

        Returns:
            PaymentInitResponse with payment URL and transaction reference

        Raises:
            ValueError: If cart not found or empty
        """
        from mentorship_lab.services.payment_service import PaymentService
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload
        from mentorship_lab.models import CartItem

        cart = await self.repo.get_active_by_user(user_id)
        if (not cart or not cart.items) and customer_email and customer_email != user_id:
            email_cart = await self.repo.get_active_by_user(customer_email)
            if email_cart and email_cart.items:
                cart = email_cart

        if not cart:
            raise ValueError("No active cart found")

        # Ensure cart retains session linkage
        cart_session_id = user_id or cart.user_id or customer_email

        # Load items with products to verify cart is not empty
        stmt = (
            select(Cart)
            .where(Cart.id == cart.id)
            .options(selectinload(Cart.items).selectinload(CartItem.product))
        )
        result = await self.session.execute(stmt)
        cart = result.scalars().first()
        if not cart or not cart.items:
            raise ValueError("Cart is empty")

        # Create payment service and initiate payment
        payment_service = PaymentService(self.session)
        request = PaymentInitRequest(
            cart_id=cart.id,
            customer_email=customer_email,
            customer_name=customer_name,
            customer_phone=customer_phone,
            metadata={"session_id": cart_session_id},
        )
        response = await payment_service.initiate_payment(request)

        return response

    async def checkout(self, user_id: str) -> CartRead | None:
        """Checkout - deactivate cart (for order creation).

        Deprecated: Use initiate_checkout instead for payment flow.
        """
        cart = await self.repo.get_active_by_user(user_id)
        if not cart:
            return None

        await self.repo.deactivate(cart.id)
        cart = await self.repo.get_by_id(cart.id)
        return await self._cart_to_read(cart)

    async def _cart_to_read(self, cart: Cart) -> CartRead:
        """Convert Cart model to CartRead schema."""
        items = []
        for item in cart.items:
            items.append(
                CartItemRead(
                    id=item.id,
                    product_id=item.product_id,
                    quantity=item.quantity,
                    price=item.price,
                    product_title=item.product.title if item.product else None,
                    subtotal=item.price * item.quantity,
                )
            )

        total = sum(item.price * item.quantity for item in cart.items)

        return CartRead(
            id=cart.id,
            user_id=cart.user_id,
            is_active=cart.is_active,
            items=items,
            total=total,
            created_at=cart.created_at.isoformat() if cart.created_at else None,
            updated_at=cart.updated_at.isoformat() if cart.updated_at else None,
        )

    async def _cart_items_to_read(self, cart: Cart) -> list:
        items = []
        for item in cart.items:
            items.append(
                CartItemRead(
                    id=item.id,
                    product_id=item.product_id,
                    quantity=item.quantity,
                    price=item.price,
                    product_title=item.product.title if item.product else None,
                    subtotal=item.price * item.quantity,
                )
            )
        return items