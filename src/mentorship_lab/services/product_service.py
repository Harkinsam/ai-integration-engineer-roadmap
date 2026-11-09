"""Product service layer - business logic for product operations."""


from sqlalchemy.ext.asyncio import AsyncSession

from mentorship_lab.models import Product
from mentorship_lab.repositories.product_repo import ProductRepository
from mentorship_lab.schemas.common import PaginationParams, ProductFilters
from mentorship_lab.schemas.product import (
    ProductCreate,
    ProductListResponse,
    ProductRead,
    ProductUpdate,
)


class ProductService:
    """Business logic for product operations."""

    def __init__(self, session: AsyncSession):
        self.repo = ProductRepository(session)

    async def get_all(
        self,
        pagination: PaginationParams,
        filters: ProductFilters,
    ) -> ProductListResponse:
        """Get paginated list of products with filters."""
        products = await self.repo.get_all(
            limit=pagination.limit,
            offset=pagination.offset,
            **filters.to_repo_kwargs(),
        )
        total = await self.repo.count_all(**filters.to_repo_kwargs())
        items = [ProductRead.model_validate(p) for p in products]
        return ProductListResponse.create(
            items=items,
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
        )

    async def get_by_id(self, product_id: int) -> ProductRead | None:
        """Get a single product by ID."""
        product = await self.repo.get_by_id(product_id)
        return ProductRead.model_validate(product) if product else None

    async def search(
        self,
        keyword: str,
        pagination: PaginationParams,
    ) -> ProductListResponse:
        """Search products by keyword."""
        products = await self.repo.search(keyword, pagination.limit, pagination.offset)
        total = await self.repo.search_count(keyword)
        items = [ProductRead.model_validate(p) for p in products]
        return ProductListResponse.create(
            items=items,
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
        )

    async def create(self, data: ProductCreate) -> ProductRead:
        """Create a new product."""
        product = Product(
            title=data.title,
            category=data.category,
            price=int(data.price),
            quantity=data.quantity,
            rating=data.rating,
            in_stock=data.in_stock,
        )
        created = await self.repo.create(product)
        return ProductRead.model_validate(created)

    async def update(self, product_id: int, data: ProductUpdate) -> ProductRead | None:
        """Update a product (partial update)."""
        product = await self.repo.get_by_id(product_id)
        if not product:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if field == "price" and value is not None:
                setattr(product, "price", int(value))
            else:
                setattr(product, field, value)

        updated = await self.repo.update(product)
        return ProductRead.model_validate(updated)

    async def delete(self, product_id: int) -> bool:
        """Delete a product by ID."""
        return await self.repo.delete(product_id)

    async def get_categories(self) -> list[str]:
        """Get all distinct categories."""
        return await self.repo.get_categories()