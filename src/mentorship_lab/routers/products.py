"""Products API router - CRUD endpoints for products."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from mentorship_lab.database import get_db
from mentorship_lab.schemas.common import PaginationParams, ProductFilters, SortParams
from mentorship_lab.schemas.product import (
    ProductCreate,
    ProductListResponse,
    ProductRead,
    ProductUpdate,
)
from mentorship_lab.services.product_service import ProductService

router = APIRouter(prefix="/products", tags=["products"])


async def get_product_service(
    session: AsyncSession = Depends(get_db),
) -> ProductService:
    """Dependency provider for ProductService."""
    return ProductService(session)


@router.get(
    "",
    response_model=ProductListResponse,
    summary="List products with pagination and filters",
)
async def list_products(
    service: Annotated[ProductService, Depends(get_product_service)],
    pagination: Annotated[PaginationParams, Depends()],
    filters: Annotated[ProductFilters, Depends()],
    sort: Annotated[SortParams, Depends()],
) -> ProductListResponse:
    """
    Get paginated list of products with optional filters.

    - **page**: Page number (1-indexed)
    - **page_size**: Items per page (max 100)
    - **search**: Search in title and category
    - **category**: Filter by category
    - **min_price**: Minimum price filter
    - **max_price**: Maximum price filter
    - **in_stock_only**: Only show in-stock products
    """
    return await service.get_all(pagination, filters)


@router.get(
    "/search",
    response_model=ProductListResponse,
    summary="Search products by keyword",
)
async def search_products(
    service: Annotated[ProductService, Depends(get_product_service)],
    q: Annotated[str, Query(..., min_length=1, description="Search keyword")],
    pagination: Annotated[PaginationParams, Depends()],
) -> ProductListResponse:
    """
    Search products by keyword in title or category.
    """
    return await service.search(q, pagination)


@router.get(
    "/categories",
    response_model=list[str],
    summary="Get all distinct categories",
)
async def get_categories(
    service: Annotated[ProductService, Depends(get_product_service)],
) -> list[str]:
    """Get list of all product categories."""
    return await service.get_categories()


@router.get(
    "/{product_id}",
    response_model=ProductRead,
    summary="Get product by ID",
)
async def get_product(
    product_id: int,
    service: Annotated[ProductService, Depends(get_product_service)],
) -> ProductRead:
    """
    Get a single product by its ID.

    Returns 404 if product not found.
    """
    product = await service.get_by_id(product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} not found",
        )
    return product


@router.post(
    "",
    response_model=ProductRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new product",
)
async def create_product(
    product_data: ProductCreate,
    service: Annotated[ProductService, Depends(get_product_service)],
) -> ProductRead:
    """
    Create a new product.

    - **title**: Product name (required)
    - **category**: Product category (required)
    - **price**: Price in dollars (required, must be > 0)
    - **quantity**: Stock quantity (default 0)
    - **rating**: Rating 0-5 (default 0)
    - **in_stock**: Availability (default true)
    """
    return await service.create(product_data)


@router.put(
    "/{product_id}",
    response_model=ProductRead,
    summary="Update a product",
)
async def update_product(
    product_id: int,
    product_data: ProductUpdate,
    service: Annotated[ProductService, Depends(get_product_service)],
) -> ProductRead:
    """
    Update an existing product (partial update).

    All fields are optional - only provided fields will be updated.
    Returns 404 if product not found.
    """
    product = await service.update(product_id, product_data)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} not found",
        )
    return product


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a product",
)
async def delete_product(
    product_id: int,
    service: Annotated[ProductService, Depends(get_product_service)],
) -> None:
    """
    Delete a product by ID.

    Returns 204 on success, 404 if not found.
    """
    deleted = await service.delete(product_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} not found",
        )