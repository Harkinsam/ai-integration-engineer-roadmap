import ssl
import sys
from contextlib import asynccontextmanager
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from mentorship_lab.config import settings


class Base(DeclarativeBase):
    pass


# Normalize database URL and configure SSL for cloud databases (e.g. Aiven)
raw_db_url = settings.database_url or ""
connect_args = {}

needs_ssl = (
    "aivencloud.com" in raw_db_url
    or "ssl-mode" in raw_db_url.lower()
    or "ssl=true" in raw_db_url.lower()
)

if needs_ssl:
    if sys.platform == "win32":
        import asyncio
        try:
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        except Exception:
            pass

    ssl_ctx = ssl.create_default_context()
    ssl_ctx.check_hostname = False
    ssl_ctx.verify_mode = ssl.CERT_NONE
    connect_args["ssl"] = ssl_ctx

# Clean URL: strip incompatible query params like ssl-mode which aiomysql rejects
parsed = urlparse(raw_db_url)
if parsed.query:
    query_params = parse_qs(parsed.query)
    filtered_query = {k: v for k, v in query_params.items() if k.lower() not in ["ssl-mode", "ssl_mode"]}
    new_query = urlencode(filtered_query, doseq=True)
    clean_db_url = urlunparse(parsed._replace(query=new_query))
else:
    clean_db_url = raw_db_url

# Ensure async driver protocol
if clean_db_url.startswith("mysql://"):
    clean_db_url = clean_db_url.replace("mysql://", "mysql+aiomysql://", 1)

engine = create_async_engine(
    clean_db_url,
    echo=settings.db_echo,
    pool_pre_ping=True,
    pool_recycle=1800,
    connect_args=connect_args,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def init_db() -> None:
    """Initialize database and ensure all tables and columns exist."""
    import mentorship_lab.models  # noqa: F401 - ensure models are registered on Base
    async with engine.begin() as conn:
        await conn.execute(text("SELECT 1"))
        await conn.run_sync(Base.metadata.create_all)

        # Ensure column compatibility and defaults across legacy schema
        try:
            await conn.execute(text("ALTER TABLE orders MODIFY COLUMN subtotal INT DEFAULT 0;"))
        except Exception:
            pass
        try:
            await conn.execute(text("ALTER TABLE orders MODIFY COLUMN total INT DEFAULT 0;"))
        except Exception:
            pass
        try:
            await conn.execute(text("ALTER TABLE orders ADD COLUMN total_amount INT DEFAULT NULL;"))
        except Exception:
            pass
        try:
            await conn.execute(text("ALTER TABLE payment_transactions ADD COLUMN gateway_ref VARCHAR(100) DEFAULT NULL;"))
        except Exception:
            pass


async def create_all_tables() -> None:
    """Create all tables - use only for tests or fresh DB setup."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db() -> None:
    await engine.dispose()


@asynccontextmanager
async def lifespan_db():
    await init_db()
    try:
        yield
    finally:
        await close_db()


async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def get_db_session() -> AsyncSession:
    """Get a database session for use outside of FastAPI dependency injection."""
    return AsyncSessionLocal()