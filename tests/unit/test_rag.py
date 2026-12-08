"""
RAG Unit Tests

Tests for semantic search with mocked embeddings (no API calls, deterministic).
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from mentorship_lab.rag.schemas import SearchFilters, SemanticSearchRequest
from mentorship_lab.rag.embeddings import EmbeddingModel, get_embedding_model


class TestEmbeddingModel:
    """Tests for the EmbeddingModel wrapper."""

    def test_singleton_pattern(self):
        """Ensure EmbeddingModel is a singleton."""
        model1 = EmbeddingModel()
        model2 = EmbeddingModel()
        assert model1 is model2

    def test_reset_instance(self):
        """Test singleton reset (for test isolation)."""
        model1 = EmbeddingModel()
        EmbeddingModel.reset_instance()
        model2 = EmbeddingModel()
        assert model1 is not model2

    @patch("mentorship_lab.rag.embeddings.SentenceTransformer")
    def test_encode_returns_list_of_lists(self, mock_st_class):
        """Test encode returns List[List[float]] format."""
        # Setup mock
        mock_model = MagicMock()
        mock_model.encode.return_value = [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]
        mock_st_class.return_value = mock_model

        EmbeddingModel.reset_instance()
        model = EmbeddingModel()
        result = model.encode(["text1", "text2"])

        assert isinstance(result, list)
        assert len(result) == 2
        assert all(isinstance(v, list) for v in result)
        assert all(isinstance(x, float) for v in result for x in v)
        mock_model.encode.assert_called_once()

    @patch("mentorship_lab.rag.embeddings.SentenceTransformer")
    def test_encode_empty_list(self, mock_st_class):
        """Test encode handles empty input."""
        EmbeddingModel.reset_instance()
        model = EmbeddingModel()
        result = model.encode([])
        assert result == []

    @patch("mentorship_lab.rag.embeddings.SentenceTransformer")
    def test_encode_single(self, mock_st_class):
        """Test encode_single returns single vector."""
        mock_model = MagicMock()
        mock_model.encode.return_value = [[0.1, 0.2, 0.3]]
        mock_st_class.return_value = mock_model

        EmbeddingModel.reset_instance()
        model = EmbeddingModel()
        result = model.encode_single("single text")

        assert isinstance(result, list)
        assert all(isinstance(x, float) for x in result)
        assert len(result) == 3


class TestSemanticSearchSchemas:
    """Tests for request/response schemas."""

    def test_search_filters_defaults(self):
        """Test SearchFilters default values."""
        filters = SearchFilters()
        assert filters.category is None
        assert filters.min_price is None
        assert filters.max_price is None
        assert filters.in_stock_only is False

    def test_search_filters_validation(self):
        """Test SearchFilters validation."""
        filters = SearchFilters(category="Phones", min_price=1000, max_price=5000, in_stock_only=True)
        assert filters.category == "Phones"
        assert filters.min_price == 1000
        assert filters.max_price == 5000
        assert filters.in_stock_only is True

    def test_search_request_validation(self):
        """Test SemanticSearchRequest validation."""
        request = SemanticSearchRequest(query="test query", top_k=10)
        assert request.query == "test query"
        assert request.top_k == 10
        assert request.filters is None

    def test_search_request_top_k_clamped(self):
        """Test top_k validation bounds."""
        with pytest.raises(ValueError):
            SemanticSearchRequest(query="test", top_k=0)
        with pytest.raises(ValueError):
            SemanticSearchRequest(query="test", top_k=51)


class TestProductToText:
    """Tests for product text conversion (ingest)."""

    def test_product_to_text_format(self):
        """Test product text representation includes key fields."""
        from mentorship_lab.rag.ingest import product_to_text
        from mentorship_lab.models.product import Product

        product = Product(
            id=1,
            title="Test Product",
            category="Electronics",
            price=29999,  # cents
            rating=4.5,
            in_stock=True,
        )

        text = product_to_text(product)

        assert "Test Product" in text
        assert "Electronics" in text
        assert "$299.99" in text  # price converted from cents
        assert "4.5" in text
        assert "Yes" in text  # in_stock


class TestBuildWhereFilter:
    """Tests for Chroma where filter construction."""

    def test_no_filters_returns_none(self):
        """Test empty filters returns None."""
        from mentorship_lab.rag.query import build_where_filter

        result = build_where_filter(None)
        assert result is None

        result = build_where_filter(SearchFilters())
        assert result is None

    def test_single_category_filter(self):
        """Test category filter."""
        from mentorship_lab.rag.query import build_where_filter

        filters = SearchFilters(category="Phones")
        result = build_where_filter(filters)

        assert result == {"category": {"$eq": "Phones"}}

    def test_price_range_filter(self):
        """Test min/max price filters."""
        from mentorship_lab.rag.query import build_where_filter

        filters = SearchFilters(min_price=1000, max_price=5000)
        result = build_where_filter(filters)

        assert "$and" in result
        conditions = result["$and"]
        assert {"price": {"$gte": 1000}} in conditions
        assert {"price": {"$lte": 5000}} in conditions

    def test_in_stock_filter(self):
        """Test in_stock_only filter."""
        from mentorship_lab.rag.query import build_where_filter

        filters = SearchFilters(in_stock_only=True)
        result = build_where_filter(filters)

        assert result == {"in_stock": {"$eq": True}}

    def test_combined_filters(self):
        """Test multiple filters combined with $and."""
        from mentorship_lab.rag.query import build_where_filter

        filters = SearchFilters(category="Phones", min_price=1000, in_stock_only=True)
        result = build_where_filter(filters)

        assert "$and" in result
        conditions = result["$and"]
        assert len(conditions) == 3


# Integration-style test with fully mocked ChromaDB
class TestSemanticSearchIntegration:
    """Integration tests with mocked ChromaDB and embeddings."""

    @pytest.fixture
    def mock_chroma_collection(self):
        """Create a mock ChromaDB collection."""
        mock_collection = MagicMock()
        mock_collection.query.return_value = {
            "ids": [["1", "2"]],
            "documents": [["doc1", "doc2"]],
            "metadatas": [[
                {"product_id": 1, "title": "Product 1", "category": "Phones", "price": 1000, "rating": 4.0, "in_stock": True},
                {"product_id": 2, "title": "Product 2", "category": "Phones", "price": 2000, "rating": 4.5, "in_stock": True},
            ]],
            "distances": [[0.2, 0.4]],  # cosine distance
        }
        mock_collection.get.return_value = {
            "ids": [["1"]],
            "metadatas": [[{"product_id": 1, "title": "Product 1", "category": "Phones", "price": 1000, "rating": 4.0, "in_stock": True}]],
        }
        return mock_collection

    @pytest.fixture
    def mock_chroma_client(self, mock_chroma_collection):
        """Create a mock ChromaDB client."""
        mock_client = MagicMock()
        mock_client.get_collection.return_value = mock_chroma_collection
        mock_client.get_or_create_collection.return_value = mock_chroma_collection
        return mock_client

    @patch("mentorship_lab.rag.query.get_chroma_client")
    @patch("mentorship_lab.rag.query.get_embedding_model")
    @pytest.mark.asyncio
    async def test_semantic_search_returns_hits(self, mock_get_model, mock_get_client, mock_chroma_client, mock_chroma_collection):
        """Test semantic_search returns ProductHit objects with scores."""
        from mentorship_lab.rag.query import semantic_search

        # Setup mocks
        mock_get_client.return_value = mock_chroma_client
        mock_model = MagicMock()
        mock_model.encode_single.return_value = [0.1] * 384
        mock_get_model.return_value = mock_model

        # Execute
        results = await semantic_search("test query", top_k=5)

        # Assert
        assert len(results) == 2
        assert all(hasattr(r, "product_id") for r in results)
        assert all(hasattr(r, "score") for r in results)
        # Score = 1 - distance/2
        assert results[0].score == 0.9  # 1 - 0.2/2
        assert results[1].score == 0.8  # 1 - 0.4/2
        mock_chroma_collection.query.assert_called_once()

    @patch("mentorship_lab.rag.query.get_chroma_client")
    @patch("mentorship_lab.rag.query.get_embedding_model")
    @pytest.mark.asyncio
    async def test_semantic_search_with_filters(self, mock_get_model, mock_get_client, mock_chroma_client, mock_chroma_collection):
        """Test semantic_search passes filters to Chroma."""
        from mentorship_lab.rag.query import semantic_search
        from mentorship_lab.rag.schemas import SearchFilters

        mock_get_client.return_value = mock_chroma_client
        mock_model = MagicMock()
        mock_model.encode_single.return_value = [0.1] * 384
        mock_get_model.return_value = mock_model

        filters = SearchFilters(category="Phones", max_price=15000)
        await semantic_search("test", top_k=5, filters=filters)

        # Verify where filter was passed
        call_args = mock_chroma_collection.query.call_args
        assert call_args.kwargs["where"] is not None
        assert "$and" in call_args.kwargs["where"]

    @patch("mentorship_lab.rag.query.get_chroma_client")
    @pytest.mark.asyncio
    async def test_get_product_by_id_found(self, mock_get_client, mock_chroma_client, mock_chroma_collection):
        """Test get_product_by_id returns ProductHit."""
        from mentorship_lab.rag.query import get_product_by_id

        mock_get_client.return_value = mock_chroma_client

        result = await get_product_by_id(1)

        assert result is not None
        assert result.product_id == 1
        assert result.score == 1.0

    @patch("mentorship_lab.rag.query.get_chroma_client")
    @pytest.mark.asyncio
    async def test_get_product_by_id_not_found(self, mock_get_client, mock_chroma_client):
        """Test get_product_by_id returns None for missing product."""
        from mentorship_lab.rag.query import get_product_by_id

        mock_collection = MagicMock()
        mock_collection.get.return_value = {"ids": [[]], "metadatas": [[]]}
        mock_chroma_client.get_collection.return_value = mock_collection
        mock_get_client.return_value = mock_chroma_client

        result = await get_product_by_id(999)

        assert result is None