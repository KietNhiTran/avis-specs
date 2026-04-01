"""Azure AI Search client for index management and document upload."""

import logging
from typing import Any

from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration,
    SearchableField,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SimpleField,
    VectorSearch,
    VectorSearchProfile,
)

from src.identity import get_credential

logger = logging.getLogger(__name__)


def _get_index_client(endpoint: str) -> SearchIndexClient:
    """Create a Search Index admin client."""
    return SearchIndexClient(endpoint=endpoint, credential=get_credential())


def _get_search_client(endpoint: str, index_name: str) -> SearchClient:
    """Create a Search data client for document operations."""
    return SearchClient(
        endpoint=endpoint,
        index_name=index_name,
        credential=get_credential(),
    )


def _build_index_definition(index_name: str) -> SearchIndex:
    """Build the rice-knowledge index schema definition."""
    fields = [
        SimpleField(
            name="id",
            type=SearchFieldDataType.String,
            key=True,
            filterable=True,
        ),
        SearchableField(
            name="title",
            type=SearchFieldDataType.String,
            filterable=True,
        ),
        SearchableField(
            name="content",
            type=SearchFieldDataType.String,
        ),
        SearchField(
            name="contentVector",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
            searchable=True,
            vector_search_dimensions=1536,
            vector_search_profile_name="hnsw-profile",
        ),
        SimpleField(
            name="source",
            type=SearchFieldDataType.String,
            filterable=True,
        ),
        SimpleField(
            name="category",
            type=SearchFieldDataType.String,
            filterable=True,
        ),
        SimpleField(
            name="language",
            type=SearchFieldDataType.String,
            filterable=True,
        ),
        SimpleField(
            name="cropType",
            type=SearchFieldDataType.String,
            filterable=True,
        ),
    ]

    vector_search = VectorSearch(
        algorithms=[
            HnswAlgorithmConfiguration(name="hnsw-algo"),
        ],
        profiles=[
            VectorSearchProfile(
                name="hnsw-profile",
                algorithm_configuration_name="hnsw-algo",
            ),
        ],
    )

    return SearchIndex(
        name=index_name,
        fields=fields,
        vector_search=vector_search,
    )


def ensure_index_exists(endpoint: str, index_name: str) -> None:
    """Create or update the AI Search index schema."""
    index_client = _get_index_client(endpoint)
    index_definition = _build_index_definition(index_name)

    try:
        index_client.create_or_update_index(index_definition)
        logger.info("Search index '%s' created/updated successfully", index_name)
    except Exception:
        logger.exception("Failed to create/update search index '%s'", index_name)
        raise


def upload_documents(
    endpoint: str,
    index_name: str,
    documents: list[dict[str, Any]],
) -> int:
    """Upload documents to the AI Search index.

    Returns the count of successfully uploaded documents.
    """
    search_client = _get_search_client(endpoint, index_name)

    try:
        result = search_client.upload_documents(documents=documents)
        succeeded = sum(1 for r in result if r.succeeded)
        failed = sum(1 for r in result if not r.succeeded)
        if failed > 0:
            logger.warning(
                "Document upload: %d succeeded, %d failed", succeeded, failed
            )
        else:
            logger.info("All %d documents uploaded successfully", succeeded)
        return succeeded
    except Exception:
        logger.exception("Failed to upload documents to index '%s'", index_name)
        raise