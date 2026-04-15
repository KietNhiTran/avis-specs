"""Azure AI Search client for RAG knowledge retrieval.

Provides a thin wrapper around ``azure-search-documents`` that:

* authenticates with ``DefaultAzureCredential`` (managed identity in prod,
  az CLI locally)
* supports both keyword and vector (hybrid) search
* returns typed ``SearchResult`` dataclass instances
* is safe to share across agents via ``avis_shared``

Usage::

    from avis_shared.clients.search import RAGSearchClient

    client = RAGSearchClient(
        endpoint="https://zd-srch-avis-dev-sea.search.windows.net",
        index_name="avis-rag-knowledge",
    )
    results = client.search("rice planting techniques", top=5, topic="agronomic")
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Sequence

from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizedQuery

logger = logging.getLogger(__name__)

# Default embedding dimensions matching the deployed model (text-embedding-3-large @ 1536)
DEFAULT_VECTOR_DIMENSIONS = 1536


@dataclass(frozen=True, slots=True)
class SearchResult:
    """Single RAG search hit."""

    content: str
    title: str
    source_file: str
    crop: str = ""
    region: str = ""
    topic: str = ""
    priority: int = 0
    content_type: str = ""
    source_org: str = ""
    score: float = 0.0


class RAGSearchClient:
    """High-level Azure AI Search client for the AVIS knowledge base.

    Parameters
    ----------
    endpoint : str
        Azure AI Search endpoint URL.
    index_name : str
        Name of the search index (default ``avis-rag-knowledge``).
    credential : optional
        Azure credential. Falls back to ``DefaultAzureCredential()``.
    """

    _SELECT_FIELDS = [
        "content",
        "title",
        "crop",
        "region",
        "topic",
        "priority",
        "content_type",
        "source_org",
        "source_file",
    ]

    def __init__(
        self,
        endpoint: str,
        index_name: str = "avis-rag-knowledge",
        credential: Any | None = None,
    ) -> None:
        self._endpoint = endpoint
        self._index_name = index_name
        self._credential = credential or DefaultAzureCredential()
        self._client = SearchClient(
            endpoint=self._endpoint,
            index_name=self._index_name,
            credential=self._credential,
        )

    # ── Public API ─────────────────────────────────────────────────────────

    def search(
        self,
        query: str,
        *,
        top: int = 5,
        crop: str | None = None,
        region: str | None = None,
        topic: str | None = None,
        vector: list[float] | None = None,
    ) -> list[SearchResult]:
        """Run a keyword or hybrid search against the RAG index.

        Parameters
        ----------
        query : str
            Natural-language query text.
        top : int
            Maximum results to return.
        crop, region, topic : str, optional
            OData equality filters (ANDed together).
        vector : list[float], optional
            Pre-computed embedding vector for hybrid search. When provided,
            the search combines keyword scoring with vector similarity.

        Returns
        -------
        list[SearchResult]
        """
        filters = self._build_filter(crop=crop, region=region, topic=topic)

        kwargs: dict[str, Any] = {
            "search_text": query,
            "top": top,
            "select": self._SELECT_FIELDS,
        }
        if filters:
            kwargs["filter"] = filters
        if vector:
            kwargs["vector_queries"] = [
                VectorizedQuery(
                    vector=vector,
                    k_nearest_neighbors=top,
                    fields="content_vector",
                )
            ]

        results: list[SearchResult] = []
        for doc in self._client.search(**kwargs):
            results.append(
                SearchResult(
                    content=doc.get("content", ""),
                    title=doc.get("title", ""),
                    source_file=doc.get("source_file", ""),
                    crop=doc.get("crop", ""),
                    region=doc.get("region", ""),
                    topic=doc.get("topic", ""),
                    priority=doc.get("priority", 0),
                    content_type=doc.get("content_type", ""),
                    source_org=doc.get("source_org", ""),
                    score=doc.get("@search.score", 0.0),
                )
            )
        return results

    def search_by_vector(
        self,
        vector: list[float],
        *,
        top: int = 5,
        crop: str | None = None,
        region: str | None = None,
        topic: str | None = None,
    ) -> list[SearchResult]:
        """Pure vector (semantic) search — no keyword text."""
        return self.search(
            query="*",
            top=top,
            crop=crop,
            region=region,
            topic=topic,
            vector=vector,
        )

    # ── Internals ──────────────────────────────────────────────────────────

    @staticmethod
    def _build_filter(
        *,
        crop: str | None = None,
        region: str | None = None,
        topic: str | None = None,
    ) -> str:
        """Build an OData filter string from optional parameters."""
        parts: list[str] = []
        if crop:
            parts.append(f"crop eq '{crop}'")
        if region:
            parts.append(f"region eq '{region}'")
        if topic:
            parts.append(f"topic eq '{topic}'")
        return " and ".join(parts)
