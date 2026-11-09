"""Dependency injection providers for FastAPI."""

from collections.abc import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from mentorship_lab.database import get_db
from mentorship_lab.repositories.product_repo import ProductRepository
from mentorship_lab.services.product_service import ProductService


async def get_product_repo(
    session: AsyncSession = Depends(get_db),
) -> AsyncGenerator[ProductRepository, None]:
    """Provide ProductRepository with database session."""
    yield ProductRepository(session)


async def get_product_service(
    repo: ProductRepository = Depends(get_product_repo),
) -> AsyncGenerator[ProductService, None]:
    """Provide ProductService with repository."""
    # ProductService needs session directly, but we can create it with repo's session
    # For now, get session from the repo
    service = ProductService(repo.session)
    yield service