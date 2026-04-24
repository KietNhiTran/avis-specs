"""Unit tests for avis_shared.clients.search — RAGSearchClient."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from avis_shared.clients.search import RAGSearchClient, SearchResult


# ── Fixtures ───────────────────────────────────────────────────────────────────

@pytest.fixture()
def mock_credential():
    return MagicMock()


@pytest.fixture()
def fake_search_docs():
    """Simulate azure-search-documents result objects (dict-like)."""
    return [
        {
            "content": "Rice planting in Mekong Delta requires...",
            "title": "Early Rice Planting",
            "source_file": "v06-cgiar-early-rice-planting.pdf",
            "crop": "rice",
            "region": "vietnam-mekong-delta",
            "topic": "climate-adaptation",
            "priority": 1,
            "content_type": "research-paper",
            "source_org": "CGIAR",
            "@search.score": 4.25,
        },
        {
            "content": "Salinity intrusion affects shrimp...",
            "title": "Climate Risk Rice Shrimp",
            "source_file": "v03-cgiar-climate-risk.pdf",
            "crop": "rice",
            "region": "vietnam-mekong-delta",
            "topic": "climate-adaptation",
            "priority": 1,
            "content_type": "research-paper",
            "source_org": "CGIAR",
            "@search.score": 3.80,
        },
    ]


@pytest.fixture()
def client(mock_credential):
    with patch("avis_shared.clients.search.SearchClient") as MockSC:
        c = RAGSearchClient(
            endpoint="https://test.search.windows.net",
            index_name="test-index",
            credential=mock_credential,
        )
        MockSC.assert_called_once_with(
            endpoint="https://test.search.windows.net",
            index_name="test-index",
            credential=mock_credential,
        )
        yield c


# ── Tests ──────────────────────────────────────────────────────────────────────

class TestSearchResult:
    def test_frozen_dataclass(self):
        r = SearchResult(content="test", title="t", source_file="f.pdf")
        assert r.content == "test"
        assert r.crop == ""  # default
        with pytest.raises(AttributeError):
            r.content = "mutated"  # type: ignore[misc]


class TestBuildFilter:
    def test_no_filters(self):
        assert RAGSearchClient._build_filter() == ""

    def test_single_filter(self):
        assert RAGSearchClient._build_filter(crop="rice") == "crop eq 'rice'"

    def test_multiple_filters(self):
        f = RAGSearchClient._build_filter(
            crop="rice", region="vietnam-mekong-delta", topic="climate-adaptation"
        )
        assert "crop eq 'rice'" in f
        assert "region eq 'vietnam-mekong-delta'" in f
        assert "topic eq 'climate-adaptation'" in f
        assert f.count(" and ") == 2

    def test_none_values_ignored(self):
        f = RAGSearchClient._build_filter(crop=None, region="global")
        assert f == "region eq 'global'"


class TestSearch:
    def test_keyword_search(self, client, fake_search_docs):
        client._client.search = MagicMock(return_value=iter(fake_search_docs))
        results = client.search("rice planting", top=2)

        assert len(results) == 2
        assert all(isinstance(r, SearchResult) for r in results)
        assert results[0].title == "Early Rice Planting"
        assert results[0].score == 4.25
        assert results[1].source_file == "v03-cgiar-climate-risk.pdf"

        # Verify call args
        call_kwargs = client._client.search.call_args[1]
        assert call_kwargs["search_text"] == "rice planting"
        assert call_kwargs["top"] == 2
        assert "filter" not in call_kwargs

    def test_search_with_filters(self, client, fake_search_docs):
        client._client.search = MagicMock(return_value=iter(fake_search_docs))
        client.search("test", crop="rice", region="vietnam-mekong-delta")

        call_kwargs = client._client.search.call_args[1]
        assert "crop eq 'rice'" in call_kwargs["filter"]
        assert "region eq 'vietnam-mekong-delta'" in call_kwargs["filter"]

    def test_hybrid_search_with_vector(self, client, fake_search_docs):
        client._client.search = MagicMock(return_value=iter(fake_search_docs))
        vector = [0.1] * 1536
        client.search("test", vector=vector, top=3)

        call_kwargs = client._client.search.call_args[1]
        assert "vector_queries" in call_kwargs
        vq = call_kwargs["vector_queries"][0]
        assert vq.vector == vector
        assert vq.k_nearest_neighbors == 3
        assert vq.fields == "content_vector"

    def test_empty_results(self, client):
        client._client.search = MagicMock(return_value=iter([]))
        results = client.search("nonexistent topic")
        assert results == []

    def test_missing_fields_use_defaults(self, client):
        """Documents with missing optional fields should not raise."""
        sparse_doc = {"content": "text", "title": "t", "source_file": "f.pdf"}
        client._client.search = MagicMock(return_value=iter([sparse_doc]))
        results = client.search("test")
        assert len(results) == 1
        assert results[0].crop == ""
        assert results[0].score == 0.0


class TestSearchByVector:
    def test_delegates_to_search(self, client, fake_search_docs):
        client._client.search = MagicMock(return_value=iter(fake_search_docs))
        vector = [0.5] * 1536
        results = client.search_by_vector(vector, top=2, topic="agronomic")

        assert len(results) == 2
        call_kwargs = client._client.search.call_args[1]
        assert call_kwargs["search_text"] == "*"
        assert "topic eq 'agronomic'" in call_kwargs["filter"]


class TestDefaultCredential:
    def test_uses_default_credential_when_none_provided(self):
        with patch("avis_shared.clients.search.SearchClient"):
            with patch("avis_shared.clients.search.DefaultAzureCredential") as MockCred:
                RAGSearchClient(endpoint="https://test.search.windows.net")
                MockCred.assert_called_once()
