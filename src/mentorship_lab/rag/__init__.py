"""
RAG Package

Retrieval-Augmented Generation module for semantic product search.

Components:
- config: Settings (Chroma path, embedding model, etc.)
- embeddings: Embedding model wrapper (sentence-transformers)
- ingest: Pipeline to read MySQL -> embed -> upsert ChromaDB
- query: Semantic search over ChromaDB
- schemas: Pydantic request/response models
- router: FastAPI endpoints (/search/semantic, /search/product/{id})

Usage:
    from mentorship_lab.rag import router as rag_router
    app.include_router(rag_router)

    # Run ingest:
    python -m mentorship_lab.rag.ingest
"""

from mentorship_lab.rag.router import router as rag_router

__all__ = ["rag_router"]