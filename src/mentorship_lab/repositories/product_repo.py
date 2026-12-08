"""Product repository for data access operations."""


from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from mentorship_lab.models import Product


class ProductRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, product_id: int) -> Product | None:
        stmt = select(Product).where(Product.id == product_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        limit: int = 50,
        offset: int = 0,
        category: str | None = None,
        min_price: int | None = None,
        max_price: int | None = None,
        in_stock_only: bool = False,
    ) -> list[Product]:
        stmt = select(Product)

        conditions = []
        if category:
            conditions.append(Product.category.ilike(category))
        if min_price is not None:
            conditions.append(Product.price >= min_price)
        if max_price is not None:
            conditions.append(Product.price <= max_price)
        if in_stock_only:
            conditions.append(Product.in_stock.is_(True))

        if conditions:
            stmt = stmt.where(*conditions)

        stmt = stmt.order_by(Product.id).limit(limit).offset(offset)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def search(
        self,
        keyword: str,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Product]:
        stmt = (
            select(Product)
            .where(
                or_(
                    Product.title.ilike(f"%{keyword}%"),
                    Product.category.ilike(f"%{keyword}%"),
                )
            )
            .order_by(Product.id)
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_all(
        self,
        category: str | None = None,
        min_price: int | None = None,
        max_price: int | None = None,
        in_stock_only: bool = False,
    ) -> int:
        stmt = select(func.count(Product.id))

        conditions = []
        if category:
            conditions.append(Product.category.ilike(category))
        if min_price is not None:
            conditions.append(Product.price >= min_price)
        if max_price is not None:
            conditions.append(Product.price <= max_price)
        if in_stock_only:
            conditions.append(Product.in_stock.is_(True))

        if conditions:
            stmt = stmt.where(*conditions)

        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def search_count(self, keyword: str) -> int:
        stmt = select(func.count(Product.id)).where(
            or_(
                Product.title.ilike(f"%{keyword}%"),
                Product.category.ilike(f"%{keyword}%"),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def get_categories(self) -> list[str]:
        stmt = select(Product.category).distinct().order_by(Product.category)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create(self, product: Product) -> Product:
        self.session.add(product)
        await self.session.flush()
        await self.session.refresh(product)
        return product

    async def update(self, product: Product) -> Product:
        await self.session.flush()
        await self.session.refresh(product)
        return product

    async def delete(self, product_id: int) -> bool:
        product = await self.get_by_id(product_id)
        if product:
            await self.session.delete(product)
            return True
        return False