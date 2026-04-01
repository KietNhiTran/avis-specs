"""Azure AI Search client for RAG knowledge queries."""

from functools import lru_cache
from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizedQuery
from app.config import get_settings
from app.identity import get_credential
import structlog

logger = structlog.get_logger()


@lru_cache()
def get_search_client() -> SearchClient:
    """Create and cache the AI Search client with managed identity."""
    settings = get_settings()
    credential = get_credential()

    logger.info(
        "Initializing AI Search client",
        endpoint=settings.ai_search_endpoint,
        index=settings.ai_search_index,
    )
    return SearchClient(
        endpoint=settings.ai_search_endpoint,
        index_name=settings.ai_search_index,
        credential=credential,
    )


def hybrid_search(
    query_text: str,
    query_vector: list[float] | None = None,
    category_filter: str = "market",
    top: int = 5,
) -> list[dict]:
    """Perform hybrid (vector + keyword) search against the knowledge index.

    Args:
        query_text: Natural language query.
        query_vector: Optional embedding vector for semantic search.
        category_filter: Category filter (default: market).
        top: Number of results to return.

    Returns:
        List of search result dictionaries with content and metadata.
    """
    client = get_search_client()

    vector_queries = []
    if query_vector:
        vector_queries.append(
            VectorizedQuery(
                vector=query_vector,
                k_nearest_neighbors=top,
                fields="contentVector",
            )
        )

    filter_expr = f"category eq '{category_filter}' and cropType eq 'rice'"

    try:
        results = client.search(
            search_text=query_text,
            vector_queries=vector_queries if vector_queries else None,
            filter=filter_expr,
            top=top,
            select=["id", "title", "content", "source", "category", "language"],
        )

        documents = []
        for result in results:
            documents.append(
                {
                    "id": result.get("id", ""),
                    "title": result.get("title", ""),
                    "content": result.get("content", ""),
                    "source": result.get("source", ""),
                    "category": result.get("category", ""),
                    "score": result.get("@search.score", 0.0),
                }
            )

        logger.info("Search completed", query=query_text[:50], results_count=len(documents))
        return documents

    except Exception as e:
        logger.error("Search failed", error=str(e), query=query_text[:50])
        return []