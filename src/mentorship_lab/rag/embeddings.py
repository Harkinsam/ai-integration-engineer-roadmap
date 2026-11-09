"""
Embeddings Wrapper

Provides a clean interface around sentence-transformers for generating embeddings.
Designed to be easily mockable in tests (see tests/unit/test_rag.py).
"""

import logging
from typing import List

import numpy as np
from sentence_transformers import SentenceTransformer

from mentorship_lab.rag.config import rag_settings

logger = logging.getLogger(__name__)


class EmbeddingModel:
    """
    Wrapper around sentence-transformers model.

    Features:
    - Lazy loading (model loads on first use)
    - Single instance reuse (avoids reloading)
    - Consistent output format (List[List[float]])
    - Easy to mock in tests
    """

    _instance: "EmbeddingModel | None" = None
    _model: SentenceTransformer | None = None

    def __new__(cls) -> "EmbeddingModel":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def _load_model(self) -> SentenceTransformer:
        """Load the embedding model (called once on first use)."""
        if self._model is None:
            logger.info("Loading embedding model: %s", rag_settings.embedding_model)
            try:
                import torch
                torch.set_num_threads(1)
            except Exception:
                pass
            self._model = SentenceTransformer(
                rag_settings.embedding_model,
                device=rag_settings.device or "cpu",
            )
            import gc
            gc.collect()
            logger.info("Embedding model loaded successfully")
        return self._model

    def encode(self, texts: List[str]) -> List[List[float]]:
        """
        Encode a list of texts into embeddings.

        Args:
            texts: List of strings to embed

        Returns:
            List of embedding vectors (each is List[float])
        """
        if not texts:
            return []

        model = self._load_model()
        # sentence-transformers returns numpy array, convert to list for JSON serialization
        embeddings = model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
        # Handle both numpy array and list (for mocked tests)
        if hasattr(embeddings, 'tolist'):
            return embeddings.tolist()
        return embeddings

    def encode_single(self, text: str) -> List[float]:
        """Encode a single text string."""
        return self.encode([text])[0]

    @classmethod
    def reset_instance(cls) -> None:
        """Reset singleton instance (useful for testing)."""
        cls._instance = None
        cls._model = None


def get_embedding_model() -> EmbeddingModel:
    """Dependency injection helper for FastAPI."""
    return EmbeddingModel()