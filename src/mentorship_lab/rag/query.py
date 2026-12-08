"""
Query Module

Semantic search over product embeddings in ChromaDB.
Returns grounded product hits with scores and metadata.
"""

import asyncio
import logging
from typing import List, Optional

import chromadb

from mentorship_lab.rag.config import rag_settings
from mentorship_lab.rag.embeddings import get_embedding_model
from mentorship_lab.rag.schemas import ProductHit, SearchFilters

logger = logging.getLogger(__name__)


def get_chroma_client() -> chromadb.PersistentClient:
    """Get ChromaDB persistent client."""
    return chromadb.PersistentClient(path=rag_settings.chroma_path)


def get_collection(client: chromadb.PersistentClient):
    """Get the products collection, or create it if it does not exist yet."""
    return client.get_or_create_collection(
        name=rag_settings.collection_name,
        metadata={"hnsw:space": "cosine"},
    )


def build_where_filter(filters: Optional[SearchFilters]) -> Optional[dict]:
    """
    Build Chroma where filter from SearchFilters.

    Chroma uses a simple filter syntax: {"field": {"$operator": value}}
    Supported operators: $eq, $ne, $gt, $gte, $lt, $lte, $in, $nin
    """
    if not filters:
        return None

    conditions = []

    if filters.category:
        conditions.append({"category": {"$eq": filters.category}})

    if filters.min_price is not None:
        conditions.append({"price": {"$gte": filters.min_price}})

    if filters.max_price is not None:
        conditions.append({"price": {"$lte": filters.max_price}})

    if filters.in_stock_only:
        conditions.append({"in_stock": {"$eq": True}})

    if not conditions:
        return None

    if len(conditions) == 1:
        return conditions[0]

    return {"$and": conditions}


async def semantic_search(
    query: str,
    top_k: int = 5,
    filters: Optional[SearchFilters] = None,
) -> List[ProductHit]:
    """
    Perform semantic search over product embeddings.

    Args:
        query: Natural language search query
        top_k: Number of results to return (clamped to max_top_k)
        filters: Optional metadata filters (category, price range, stock)

    Returns:
        List of ProductHit sorted by relevance (highest score first)
    """
    # Clamp top_k to configured maximum
    top_k = min(top_k, rag_settings.max_top_k)

    logger.info("Semantic search: query='%s', top_k=%d, filters=%s", query, top_k, filters)

    # 1. Embed the query (run off main thread to prevent blocking event loop)
    embedding_model = get_embedding_model()
    query_embedding = await asyncio.to_thread(embedding_model.encode_single, query)

    # 2. Build metadata filter
    where_filter = build_where_filter(filters)

    # 3. Query ChromaDB
    client = get_chroma_client()
    collection = get_collection(client)

    count = await asyncio.to_thread(collection.count)
    if count == 0:
        logger.info("Chroma collection '%s' is empty, attempting auto-ingest...", rag_settings.collection_name)
        try:
            from mentorship_lab.rag.ingest import ingest_products
            await ingest_products()
            collection = get_collection(client)
            count = await asyncio.to_thread(collection.count)
        except Exception as e:
            logger.warning("Auto-ingest failed: %s", e)

    if count == 0:
        logger.info("Chroma collection '%s' has 0 products, returning 0 hits", rag_settings.collection_name)
        return []

    results = await asyncio.to_thread(
        collection.query,
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where_filter,
        include=["documents", "metadatas", "distances"],
    )

    # 4. Convert to ProductHit objects
    hits = []
    if results["ids"] and results["ids"][0]:
        for idx, doc_id in enumerate(results["ids"][0]):
            metadata = results["metadatas"][0][idx]
            distance = results["distances"][0][idx]
            # Chroma returns cosine distance (0=identical, 2=opposite)
            # Convert to similarity score: 1 - distance/2 = cosine similarity
            score = 1.0 - (distance / 2.0)

            hits.append(
                ProductHit(
                    product_id=metadata["product_id"],
                    title=metadata["title"],
                    category=metadata["category"],
                    price=metadata["price"],
                    rating=metadata["rating"],
                    in_stock=metadata["in_stock"],
                    score=round(score, 4),
                )
            )

    logger.info("Search returned %d hits", len(hits))
    return hits


async def get_product_by_id(product_id: int) -> Optional[ProductHit]:
    """
    Direct lookup by product_id (exact match, no embedding).

    Useful for fetching full details after semantic search returns IDs.
    """
    client = get_chroma_client()
    collection = get_collection(client)

    results = collection.get(
        ids=[str(product_id)],
        include=["metadatas"],
    )

    if not results["ids"] or not results["ids"][0]:
        return None

    # Chroma returns metadatas as list of lists: [[{...}]]
    metadata_list = results["metadatas"][0] if results["metadatas"] else None
    if not metadata_list:
        return None
    metadata = metadata_list[0]  # Get the actual dict

    return ProductHit(
        product_id=metadata["product_id"],
        title=metadata["title"],
        category=metadata["category"],
        price=metadata["price"],
        rating=metadata["rating"],
        in_stock=metadata["in_stock"],
        score=1.0,  # Exact match
    )