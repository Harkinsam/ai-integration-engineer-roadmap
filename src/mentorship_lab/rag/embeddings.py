"""
Embeddings Wrapper

Provides a clean interface around Google Generative AI embeddings for semantic search.
Uses Google Gemini Embedding API (models/gemini-embedding-001) with native batching & rate-limit handling.
Completely eliminates local PyTorch memory overhead while preserving 100% full semantic vector search.
"""

import logging
import os
import time
from typing import List

from google import genai
from mentorship_lab.config import settings

logger = logging.getLogger(__name__)


class EmbeddingModel:
    """
    Wrapper around Google GenAI Embeddings (cloud-based).

    Features:
    - Zero local PyTorch RAM usage (<60MB memory footprint)
    - High-quality 3072-dimensional semantic embeddings
    - Native batching & automatic backoff for free-tier rate limits
    - Compatible with ChromaDB vector search
    """

    _instance: "EmbeddingModel | None" = None
    _client: genai.Client | None = None

    def __new__(cls) -> "EmbeddingModel":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def _get_client(self) -> genai.Client:
        if self._client is None:
            api_key = os.getenv("GOOGLE_API_KEY") or settings.google_api_key
            logger.info("Initializing Google Gemini Embeddings client")
            self._client = genai.Client(api_key=api_key)
        return self._client

    def encode(self, texts: List[str]) -> List[List[float]]:
        """Encode a list of texts using Google GenAI with batching and backoff."""
        if not texts:
            return []

        client = self._get_client()
        all_vectors = []
        batch_size = 25

        for i in range(0, len(texts), batch_size):
            chunk = texts[i : i + batch_size]
            for attempt in range(6):
                try:
                    response = client.models.embed_content(
                        model="models/gemini-embedding-001",
                        contents=chunk,
                    )
                    for emb in response.embeddings:
                        all_vectors.append(emb.values)
                    break
                except Exception as e:
                    if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                        logger.warning("Google embedding rate limit hit, backing off 12s... (attempt %d/6)", attempt + 1)
                        time.sleep(12)
                    else:
                        raise e

            if i + batch_size < len(texts):
                time.sleep(1)

        return all_vectors

    def encode_single(self, text: str) -> List[float]:
        """Encode a single text string."""
        client = self._get_client()
        for attempt in range(5):
            try:
                response = client.models.embed_content(
                    model="models/gemini-embedding-001",
                    contents=[text],
                )
                return response.embeddings[0].values
            except Exception as e:
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    time.sleep(3)
                else:
                    raise e
        raise RuntimeError("Failed to encode text after retries")

    @classmethod
    def reset_instance(cls) -> None:
        """Reset singleton instance."""
        cls._instance = None
        cls._client = None


# Module-level singleton accessor
_embedding_model: EmbeddingModel | None = None


def get_embedding_model() -> EmbeddingModel:
    """Get the singleton EmbeddingModel instance."""
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = EmbeddingModel()
    return _embedding_model
