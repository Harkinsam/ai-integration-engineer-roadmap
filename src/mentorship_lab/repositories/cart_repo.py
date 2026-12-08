"""Cart repository for data access operations."""


from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from mentorship_lab.models import Cart, CartItem


class CartRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, cart_id: int) -> Cart | None:
        stmt = select(Cart).where(Cart.id == cart_id).options(
            selectinload(Cart.items).selectinload(CartItem.product)
        ).execution_options(populate_existing=True)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_active_by_user(self, user_id: str) -> Cart | None:
        stmt = (
            select(Cart)
            .where(Cart.user_id == user_id, Cart.is_active)
            .options(selectinload(Cart.items).selectinload(CartItem.product))
            .order_by(Cart.id.desc())
        )
        result = await self.session.execute(stmt)
        carts = list(result.scalars().all())
        if not carts:
            return None
        # Prefer the most recent cart that actually has items
        for c in carts:
            if c.items and len(c.items) > 0:
                return c
        return carts[0]

    async def create(self, user_id: str) -> Cart:
        cart = Cart(user_id=user_id)
        self.session.add(cart)
        await self.session.flush()
        await self.session.refresh(cart)
        return cart

    async def get_or_create_active(self, user_id: str) -> Cart:
        cart = await self.get_active_by_user(user_id)
        if cart is None:
            cart = await self.create(user_id)
        return cart

    async def add_item(
        self, cart_id: int, product_id: int, quantity: int, price: int
    ) -> CartItem:
        # Check if item already exists
        stmt = select(CartItem).where(
            CartItem.cart_id == cart_id, CartItem.product_id == product_id
        )
        result = await self.session.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            existing.quantity += quantity
            existing.price = price  # Update price to current
            await self.session.flush()
            await self.session.refresh(existing)
            return existing

        item = CartItem(
            cart_id=cart_id,
            product_id=product_id,
            quantity=quantity,
            price=price,
        )
        self.session.add(item)
        await self.session.flush()
        await self.session.refresh(item)
        return item

    async def update_item_quantity(
        self, cart_id: int, product_id: int, quantity: int
    ) -> CartItem | None:
        stmt = select(CartItem).where(
            CartItem.cart_id == cart_id, CartItem.product_id == product_id
        )
        result = await self.session.execute(stmt)
        item = result.scalar_one_or_none()

        if item is None:
            return None

        if quantity <= 0:
            await self.session.delete(item)
        else:
            item.quantity = quantity
        await self.session.flush()
        return item

    async def remove_item(self, cart_id: int, product_id: int) -> bool:
        stmt = select(CartItem).where(
            CartItem.cart_id == cart_id, CartItem.product_id == product_id
        )
        result = await self.session.execute(stmt)
        item = result.scalar_one_or_none()

        if item:
            await self.session.delete(item)
            await self.session.flush()
            return True
        return False

    async def clear_cart(self, cart_id: int) -> None:
        stmt = select(CartItem).where(CartItem.cart_id == cart_id)
        result = await self.session.execute(stmt)
        for item in result.scalars().all():
            await self.session.delete(item)
        await self.session.flush()

    async def get_cart_total(self, cart_id: int) -> int:
        stmt = select(func.sum(CartItem.price * CartItem.quantity)).where(
            CartItem.cart_id == cart_id
        )
        result = await self.session.execute(stmt)
        return result.scalar() or 0

    async def get_cart_item_count(self, cart_id: int) -> int:
        stmt = select(func.sum(CartItem.quantity)).where(CartItem.cart_id == cart_id)
        result = await self.session.execute(stmt)
        return result.scalar() or 0

    async def deactivate(self, cart_id: int) -> bool:
        cart = await self.get_by_id(cart_id)
        if cart:
            cart.is_active = False
            await self.session.flush()
            return True
        return False