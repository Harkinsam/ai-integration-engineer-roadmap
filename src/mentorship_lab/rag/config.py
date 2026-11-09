"""
RAG Configuration

Centralized settings for the retrieval pipeline:
- ChromaDB persistence path
- Embedding model name
- Collection name
- Search defaults
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Always anchor data/chroma to the repository root directory
PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CHROMA_PATH = str(PROJECT_ROOT / "data" / "chroma")


class RagSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        env_prefix="RAG_",
    )

    # ChromaDB persistence directory (anchored to repository root)
    chroma_path: str = DEFAULT_CHROMA_PATH

    # Collection name for product embeddings (Gemini 3072-dim vectors)
    collection_name: str = "products_gemini"

    # Embedding model (Google Gemini cloud API)
    embedding_model: str = "models/gemini-embedding-001"

    # Default number of results for semantic search
    default_top_k: int = 5

    # Maximum results allowed per request (prevents abuse)
    max_top_k: int = 50

    # Device for embeddings: "cpu", "cuda", "mps" (auto-detect if None)
    device: str | None = None


rag_settings = RagSettings()