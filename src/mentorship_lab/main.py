"""
FastAPI Application Entrypoint

This is the main   entry point for the Mentorship Lab API.
It configures the FastAPI app, database lifecycle, and health checks.

Run options:
    # Direct (reads .env for host/port)
    python -m mentorship_lab.main

    # Via uvicorn CLI (overrides .env)
    uvicorn mentorship_lab.main:app --reload --port 3000
"""

from contextlib import asynccontextmanager
from pathlib import Path

import logging
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from mentorship_lab.agent.client import close_backend_client
from mentorship_lab.config import settings
from mentorship_lab.database import close_db, get_db, init_db
from mentorship_lab.agent import agent_router
from mentorship_lab.rag import rag_router
from mentorship_lab.routers import cart_router, order_router, payment_router, products_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)


# =============================================================================
# LIFESPAN MANAGEMENT
# =============================================================================
# The lifespan context manager handles application startup and shutdown.
# FastAPI calls this automatically when the app starts/stops.
# This replaces the old @app.on_event("startup") / @app.on_event("shutdown").
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.

    STARTUP (before yield):
        - init_db(): Verifies database connection (migrations handle schema via Alembic).
    SHUTDOWN (after yield):
        - close_db(): Disposes the SQLAlchemy async engine connection pool.
    """
    # Startup: Initialize database (verify connection)
    await init_db()

    # Pre-warm embedding model and ChromaDB so live searches respond immediately
    try:
        import asyncio
        from mentorship_lab.rag.embeddings import get_embedding_model
        from mentorship_lab.rag.query import get_chroma_client, get_collection

        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, lambda: get_embedding_model().encode_single("warmup"))
        client = get_chroma_client()
        collection = get_collection(client)
        if collection.count() == 0:
            from mentorship_lab.rag.ingest import ingest_products
            await ingest_products()
        logging.info("RAG search engine ready: %d products indexed", collection.count())
    except Exception as e:
        logging.warning("RAG warmup skipped or failed: %s", e)

    # Application runs here (yield passes control to FastAPI)
    yield

    # Shutdown: Clean up database connections
    await close_db()
    await close_backend_client()


# =============================================================================
# FASTAPI APPLICATION INSTANCE
# =============================================================================
# Create the main FastAPI application.
# - title/version/description: Used in auto-generated OpenAPI docs (/docs, /redoc)
# - lifespan: Registers our startup/shutdown handler above
app = FastAPI(
    title="Mentorship Lab API",
    version="0.1.0",
    description="Grows from Stage 2 (REST) through agents and integration milestones.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(products_router)
app.include_router(cart_router)
app.include_router(payment_router)
app.include_router(order_router)
app.include_router(rag_router)
app.include_router(agent_router)

# Mount static files for frontend UI
STATIC_DIR = Path(__file__).parent / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")



# =============================================================================
# HEALTH CHECK ENDPOINT
# =============================================================================
@app.get("/health", tags=["health"])
async def health(db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    """
    Health check endpoint.

    Returns:
        - status: "ok" if app is running
        - database: "connected" if DB query succeeds, "disconnected" otherwise
        - environment: Current environment from settings (development/production)

    Dependency Injection:
        - db: AsyncSession from get_db() (request-scoped database session)
              FastAPI automatically calls get_db() and passes the session here.
    """
    try:
        # Simple query to verify database connectivity
        await db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "disconnected"

    return {
        "status": "ok",
        "database": db_status,
        "environment": settings.app_env,
    }


# =============================================================================
# ROOT ENDPOINT
# =============================================================================
@app.get("/", tags=["root"])
async def root(request: Request):
    """Root endpoint serving the interactive chat UI (or API info for JSON clients)."""
    index_file = STATIC_DIR / "index.html"
    accept = request.headers.get("accept", "")
    if index_file.exists() and ("text/html" in accept or "*/*" in accept):
        return FileResponse(index_file)
    return {"message": "Mentorship Lab API", "version": "0.1.0"}


# =============================================================================
# CHAT UI (Interactive Testing Suite)
# =============================================================================
@app.get("/chat", tags=["chat"])
async def chat_ui():
    """Interactive testing chat UI for the Commerce Assistant Agent."""
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return HTMLResponse("<h1>Chat UI not found</h1>", status_code=404)



# =============================================================================
# APPLICATION FACTORY
# =============================================================================
def create_app() -> FastAPI:
    """
    Factory function to create the FastAPI app.

    Useful for:
        - Testing (create fresh app instances)
        - ASGI servers that need a callable (gunicorn, uvicorn)
        - Multiple app instances with different configs
    """
    return app


# =============================================================================
# DIRECT EXECUTION ENTRY POINT
# =============================================================================
# This block runs ONLY when you execute: python -m mentorship_lab.main
# It does NOT run when imported by uvicorn or other modules.
if __name__ == "__main__":
    import uvicorn

    # Start the ASGI server using settings from .env (via config.py)
    # - host: APP_HOST from .env (default: 127.0.0.1)
    # - port: APP_PORT from .env (default: 8000)
    # - reload: Enable auto-reload on code changes (development only)
    uvicorn.run(
        "mentorship_lab.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=True,
    )