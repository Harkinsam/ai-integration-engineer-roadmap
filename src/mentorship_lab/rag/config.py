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

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CHROMA_PATH = str(PROJECT_ROOT / "data" / "chroma")
ENV_FILE = PROJECT_ROOT / ".env"


class RagSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(ENV_FILE, ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        env_prefix="RAG_",
    )

    chroma_path: str = DEFAULT_CHROMA_PATH
    collection_name: str = "products_gemini"
    embedding_model: str = "models/gemini-embedding-001"
    default_top_k: int = 5
    max_top_k: int = 50


rag_settings = RagSettings()
