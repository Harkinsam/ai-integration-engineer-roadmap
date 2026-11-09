"""
RAG Schemas

Pydantic models for semantic search API requests and responses.
"""

from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class SearchFilters(BaseModel):
    """Optional filters for semantic search."""

    category: Optional[str] = Field(default=None, description="Filter by exact category name")
    min_price: Optional[int] = Field(default=None, ge=0, description="Minimum price in cents")
    max_price: Optional[int] = Field(default=None, ge=0, description="Maximum price in cents")
    in_stock_only: bool = Field(default=False, description="Only return in-stock products")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "category": "Footwear",
                "min_price": 5000,
                "max_price": 20000,
                "in_stock_only": True,
            }
        }
    )


class SemanticSearchRequest(BaseModel):
    """Request body for semantic search endpoint."""

    query: str = Field(..., min_length=1, max_length=500, description="Natural language search query")
    top_k: int = Field(default=5, ge=1, le=50, description="Number of results to return")
    filters: Optional[SearchFilters] = Field(default=None, description="Optional metadata filters")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "query": "waterproof hiking boots under $150",
                "top_k": 5,
                "filters": {
                    "category": "Footwear",
                    "max_price": 15000,
                    "in_stock_only": True,
                },
            }
        }
    )


class ProductHit(BaseModel):
    """Single product result from semantic search."""

    product_id: int = Field(..., description="Product ID (maps to catalog)")
    title: str = Field(..., description="Product title")
    category: str = Field(..., description="Product category")
    price: int = Field(..., description="Price in cents")
    rating: float = Field(..., description="Product rating 0-5")
    in_stock: bool = Field(..., description="Availability")
    score: float = Field(..., description="Semantic similarity score (0-1, higher=more relevant)")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "product_id": 42,
                "title": "TrailBlazer Waterproof Boots",
                "category": "Footwear",
                "price": 12999,
                "rating": 4.7,
                "in_stock": True,
                "score": 0.87,
            }
        }
    )


class SemanticSearchResponse(BaseModel):
    """Response for semantic search endpoint."""

    query: str = Field(..., description="Original search query")
    results: list[ProductHit] = Field(..., description="Ranked product hits")
    total_found: int = Field(..., description="Total hits (may exceed top_k if more exist)")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "query": "waterproof hiking boots under $150",
                "results": [
                    {
                        "product_id": 42,
                        "title": "TrailBlazer Waterproof Boots",
                        "category": "Footwear",
                        "price": 12999,
                        "rating": 4.7,
                        "in_stock": True,
                        "score": 0.87,
                    }
                ],
                "total_found": 1,
            }
        }
    )