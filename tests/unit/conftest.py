import asyncio

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from mentorship_lab.database import Base
from mentorship_lab.models import Product
from mentorship_lab.repositories.product_repo import ProductRepository

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def test_engine():
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def test_session(test_engine) -> AsyncSession:
    async_session = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with async_session() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def product_repo(test_session) -> ProductRepository:
    return ProductRepository(test_session)


@pytest_asyncio.fixture(scope="function")
async def seed_products(test_session):
    products = [
        Product(
            title="iPhone 15",
            category="Phones",
            price=1200,
            quantity=15,
            rating=4.8,
            in_stock=True,
        ),
        Product(
            title="Samsung Galaxy S24",
            category="Phones",
            price=1100,
            quantity=12,
            rating=4.7,
            in_stock=True,
        ),
        Product(
            title="Dell XPS 15",
            category="Laptops",
            price=1800,
            quantity=5,
            rating=4.9,
            in_stock=True,
        ),
    ]
    for p in products:
        test_session.add(p)
    await test_session.commit()
    for p in products:
        await test_session.refresh(p)
    return products