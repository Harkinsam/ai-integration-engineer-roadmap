"""
Ingest Pipeline

Reads products from MySQL, creates text representations, generates embeddings,
and upserts into ChromaDB.

Run as a script: python -m mentorship_lab.rag.ingest
Or import and call: await ingest_products()
"""

import logging
from typing import List

import chromadb
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from mentorship_lab.database import get_db_session
from mentorship_lab.models.product import Product
from mentorship_lab.rag.config import rag_settings
from mentorship_lab.rag.embeddings import get_embedding_model

logger = logging.getLogger(__name__)


def product_to_text(product: Product) -> str:
    """
    Convert a Product to a searchable text representation.

    Strategy: Per-product chunking (1 chunk per product)
    - Concatenates title, category, price, rating, availability
    - Keeps it simple and maps 1:1 to product_id
    - Metadata stores structured fields for filtering
    """

    # Price stored in cents, convert to dollars for display


    parts = [
        product.title,
        f"Category: {product.category}",
        f"Price: ₦{product.price}",
        f"Rating: {product.rating}/5",
        f"In stock: {'Yes' if product.in_stock else 'No'}",
    ]
    return ". ".join(parts)


async def fetch_all_products(session: AsyncSession) -> List[Product]:
    """Fetch all products from the database."""
    stmt = select(Product).order_by(Product.id)
    result = await session.execute(stmt)
    return list(result.scalars().all())


def get_chroma_client() -> chromadb.PersistentClient:
    """Get or create ChromaDB persistent client."""
    return chromadb.PersistentClient(path=rag_settings.chroma_path)


def get_or_create_collection(client: chromadb.PersistentClient):
    """Get existing collection or create new one."""
    return client.get_or_create_collection(
        name=rag_settings.collection_name,
        metadata={"hnsw:space": "cosine"},  # Cosine similarity for semantic search
    )


async def ingest_products() -> int:
    """
    Full ingest pipeline: read MySQL -> embed -> upsert to Chroma.

    Idempotent: uses product_id as Chroma document ID, so re-running
    updates existing entries (safe for incremental updates).

    Returns:
        Number of products ingested
    """
    logger.info("Starting product ingest pipeline")

    # 1. Fetch products from MySQL
    async with get_db_session() as session:
        products = await fetch_all_products(session)

    if not products:
        logger.warning("No products found in database")
        return 0

    logger.info("Fetched %d products from database", len(products))

    # 2. Prepare documents for Chroma
    texts = [product_to_text(p) for p in products]
    ids = [str(p.id) for p in products]
    metadatas = [
        {
            "product_id": p.id,
            "title": p.title,
            "category": p.category,
            "price": p.price,
            "rating": p.rating,
            "in_stock": p.in_stock,
        }
        for p in products
    ]

    # 3. Generate embeddings
    logger.info("Generating embeddings for %d products", len(texts))
    embedding_model = get_embedding_model()
    embeddings = embedding_model.encode(texts)
    logger.info("Embeddings generated (dim=%d)", len(embeddings[0]))

    # 4. Upsert to ChromaDB
    client = get_chroma_client()
    try:
        client.delete_collection(name=rag_settings.collection_name)
    except Exception:
        pass
    collection = get_or_create_collection(client)

    logger.info("Upserting %d documents to Chroma collection '%s'", len(ids), rag_settings.collection_name)
    collection.upsert(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas,
    )

    logger.info("Ingest complete: %d products indexed", len(products))
    return len(products)


async def reingest_single_product(product_id: int) -> bool:
    """
    Re-ingest a single product by ID (useful for updates).

    Returns:
        True if product was found and ingested, False otherwise
    """
    async with get_db_session() as session:
        stmt = select(Product).where(Product.id == product_id)
        result = await session.execute(stmt)
        product = result.scalar_one_or_none()

    if not product:
        logger.warning("Product %d not found for re-ingest", product_id)
        return False

    text = product_to_text(product)
    embedding_model = get_embedding_model()
    embedding = embedding_model.encode_single(text)

    client = get_chroma_client()
    collection = get_or_create_collection(client)

    collection.upsert(
        ids=[str(product_id)],
        documents=[text],
        embeddings=[embedding],
        metadatas=[{
            "product_id": product.id,
            "title": product.title,
            "category": product.category,
            "price": product.price,
            "rating": product.rating,
            "in_stock": product.in_stock,
        }],
    )

    logger.info("Re-ingested product %d", product_id)
    return True


if __name__ == "__main__":
    # Allow running as script: python -m mentorship_lab.rag.ingest
    import asyncio

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    count = asyncio.run(ingest_products())
    print(f"Ingested {count} products")