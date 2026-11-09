"""
RAG Router

FastAPI endpoints for semantic product search.
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from mentorship_lab.rag.query import semantic_search, get_product_by_id
from mentorship_lab.rag.schemas import (
    SemanticSearchRequest,
    SemanticSearchResponse,
    ProductHit,
    SearchFilters,
)

logger = logging.getLogger(__name__)

# Router with prefix and tags for OpenAPI docs
router = APIRouter(prefix="/search", tags=["semantic-search"])


@router.post(
    "/semantic",
    response_model=SemanticSearchResponse,
    summary="Semantic product search",
    description="""
Search products using natural language queries.

Uses vector embeddings to find semantically relevant products,
not just keyword matches. Returns grounded product IDs that
can be used with other catalog endpoints.

Example queries:
- "waterproof hiking boots under $150"
- "comfortable running shoes for flat feet"
- "gaming laptop with good battery life"
""",
)
async def search_semantic(request: SemanticSearchRequest) -> SemanticSearchResponse:
    """
    Perform semantic search over product catalog.

    Args:
        request: Search query, result count, and optional filters

    Returns:
        Ranked product hits with similarity scores
    """
    logger.info("Semantic search request: query='%s', top_k=%d", request.query, request.top_k)

    try:
        results = await semantic_search(
            query=request.query,
            top_k=request.top_k,
            filters=request.filters,
        )

        return SemanticSearchResponse(
            query=request.query,
            results=results,
            total_found=len(results),
        )

    except Exception as e:
        logger.exception("Semantic search failed: %s", e)
        raise HTTPException(status_code=500, detail="Search service temporarily unavailable")


@router.get(
    "/semantic",
    response_model=SemanticSearchResponse,
    summary="Semantic product search (GET)",
    description="Same as POST but with query parameters for simple use cases.",
)
async def search_semantic_get(
    query: str = Query(..., min_length=1, max_length=500, description="Natural language search query"),
    top_k: int = Query(default=5, ge=1, le=50, description="Number of results"),
    category: Optional[str] = Query(default=None, description="Filter by category"),
    min_price: Optional[int] = Query(default=None, ge=0, description="Minimum price in cents"),
    max_price: Optional[int] = Query(default=None, ge=0, description="Maximum price in cents"),
    in_stock_only: bool = Query(default=False, description="Only in-stock products"),
) -> SemanticSearchResponse:
    """
    GET variant of semantic search for simple queries.

    Use POST for complex filters or longer queries.
    """
    filters = SearchFilters(
        category=category,
        min_price=min_price,
        max_price=max_price,
        in_stock_only=in_stock_only,
    )

    results = await semantic_search(query=query, top_k=top_k, filters=filters)

    return SemanticSearchResponse(
        query=query,
        results=results,
        total_found=len(results),
    )


@router.get(
    "/product/{product_id}",
    response_model=ProductHit,
    summary="Get product by ID from vector index",
    description="Direct lookup in ChromaDB (exact match, no embedding).",
)
async def get_product(product_id: int) -> ProductHit:
    """
    Fetch a single product from the vector index by ID.

    Useful for getting full details after semantic search returns IDs.
    """
    product = await get_product_by_id(product_id)

    if not product:
        raise HTTPException(status_code=404, detail=f"Product {product_id} not found in search index")

    return product