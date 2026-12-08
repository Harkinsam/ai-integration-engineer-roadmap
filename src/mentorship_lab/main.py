"""FastAPI application entrypoint."""

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

from fastapi import Depends, FastAPI, Request  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import FileResponse, HTMLResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from mentorship_lab.agent import agent_router  # noqa: E402
from mentorship_lab.agent.client import close_backend_client  # noqa: E402
from mentorship_lab.config import settings  # noqa: E402
from mentorship_lab.database import close_db, get_db, init_db  # noqa: E402
from mentorship_lab.rag import rag_router  # noqa: E402
from mentorship_lab.routers import (  # noqa: E402
    cart_router,
    order_router,
    payment_router,
    products_router,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage database and HTTP client resources across the application lifecycle."""
    await init_db()
    yield
    await close_db()
    await close_backend_client()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="E-commerce API with semantic search, Flutterwave payments, and AI assistant.",
    lifespan=lifespan,
)

cors_origins = settings.cors_origins or (
    [settings.app_base_url] if settings.app_env == "production" else ["*"]
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials="*" not in cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    products_router,
    cart_router,
    payment_router,
    order_router,
    rag_router,
    agent_router,
):
    app.include_router(router)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/health", tags=["health"])
async def health(db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    """Verify API and database connectivity."""
    try:
        await db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "disconnected"

    return {
        "status": "ok",
        "database": db_status,
        "environment": settings.app_env,
    }


@app.get("/", tags=["root"])
async def root(request: Request):
    """Serve the chat UI for browser requests or API metadata for JSON clients."""
    index_file = STATIC_DIR / "index.html"
    accept = request.headers.get("accept", "")
    if index_file.exists() and ("text/html" in accept or "*/*" in accept):
        return FileResponse(index_file)
    return {"message": settings.app_name, "version": "0.1.0"}


@app.get("/chat", tags=["chat"])
async def chat_ui():
    """Serve the commerce assistant chat UI (also used as payment callback redirect target)."""
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return HTMLResponse("<h1>Chat UI not found</h1>", status_code=404)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "mentorship_lab.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.debug,
    )
