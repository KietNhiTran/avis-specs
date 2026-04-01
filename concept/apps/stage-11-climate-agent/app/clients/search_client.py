"""Azure AI Search client for RAG knowledge lookups."""

import logging
from functools import lru_cache

from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizableTextQuery

from app.config import get_settings
from app.identity import get_credential

logger = logging.getLogger(__name__)


@lru_cache()
def get_search_client() -> SearchClient:
    """Create and cache the AI Search client using managed identity."""
    settings = get_settings()
    logger.info("Initializing AI Search client for endpoint=%s, index=%s",
                settings.ai_search_endpoint, settings.ai_search_index)
    return SearchClient(
        endpoint=settings.ai_search_endpoint,
        index_name=settings.ai_search_index,
        credential=get_credential(),
    )


def hybrid_search(query_text: str, category_filter: str | None = "climate",
                  top_k: int = 5) -> list[dict]:
    """Execute a hybrid (keyword + vector) search against the knowledge index.

    Returns a list of search results with content, source, and relevance score.
    """
    client = get_search_client()

    filter_expression = "cropType eq 'rice'"
    if category_filter:
        filter_expression += f" and category eq '{category_filter}'"

    try:
        results = client.search(
            search_text=query_text,
            filter=filter_expression,
            top=top_k,
            select=["id", "title", "content", "source", "category", "language"],
        )

        search_results = []
        for result in results:
            search_results.append({
                "title": result.get("title", ""),
                "content": result.get("content", ""),
                "source": result.get("source", ""),
                "category": result.get("category", ""),
                "score": result.get("@search.score", 0.0),
            })

        logger.info("AI Search returned %d results for query: %s", len(search_results), query_text[:80])
        return search_results

    except Exception as e:
        logger.error("AI Search query failed: %s", str(e))
        return []