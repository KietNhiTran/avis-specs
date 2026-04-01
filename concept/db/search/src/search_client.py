"""Azure AI Search index management client with managed identity authentication.

Handles index creation, update, and validation. Uses create_or_update_index
for idempotent deployments — safe to run multiple times without side effects.
"""

import logging
from typing import Optional

from azure.core.credentials import TokenCredential
from azure.core.exceptions import (
    ClientAuthenticationError,
    HttpResponseError,
    ResourceNotFoundError,
)
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import SearchIndex

logger = logging.getLogger(__name__)


def create_index_client(
    endpoint: str, credential: TokenCredential
) -> SearchIndexClient:
    """Create an authenticated SearchIndexClient for index management operations.

    The calling identity needs 'Search Service Contributor' or
    'Search Index Data Contributor' role on the AI Search service.
    """
    logger.info("Creating SearchIndexClient for endpoint=%s", endpoint)
    return SearchIndexClient(endpoint=endpoint, credential=credential)


def get_existing_index(
    client: SearchIndexClient, index_name: str
) -> Optional[SearchIndex]:
    """Check if an index already exists.

    Returns the existing SearchIndex object, or None if not found.
    """
    try:
        existing = client.get_index(index_name)
        logger.info(
            "Found existing index: name=%s, fields=%d",
            existing.name,
            len(existing.fields),
        )
        return existing
    except ResourceNotFoundError:
        logger.info("Index does not exist yet: name=%s", index_name)
        return None
    except ClientAuthenticationError:
        logger.error(
            "Authentication failed when checking index '%s'. "
            "Verify managed identity has 'Search Service Contributor' role.",
            index_name,
        )
        raise
    except HttpResponseError as e:
        logger.error(
            "Error checking index existence: %s (status=%s)",
            e.message,
            e.status_code,
        )
        raise


def create_or_update_index(
    client: SearchIndexClient, index: SearchIndex
) -> SearchIndex:
    """Create or update the search index (idempotent).

    Uses create_or_update_index which handles both creation of new indexes
    and schema updates to existing indexes. Safe to run multiple times.
    """
    try:
        result = client.create_or_update_index(index)
        logger.info(
            "Index created/updated successfully: name=%s, fields=%d",
            result.name,
            len(result.fields),
        )
        return result
    except ClientAuthenticationError:
        logger.error(
            "Authentication failed. Verify managed identity has "
            "'Search Service Contributor' role on the AI Search service."
        )
        raise
    except HttpResponseError as e:
        if e.status_code == 403:
            logger.error(
                "Authorization failed (403). The identity is authenticated but "
                "lacks permissions. Assign 'Search Service Contributor' role."
            )
        else:
            logger.error(
                "Failed to create/update index: %s (status=%s)",
                e.message,
                e.status_code,
            )
        raise


def validate_index(client: SearchIndexClient, index_name: str) -> dict:
    """Validate the deployed index and return a summary.

    Reads back the index from the service and produces a dict with
    field counts, names, and vector search configuration status.
    """
    index = client.get_index(index_name)

    field_names = [f.name for f in index.fields]
    vector_fields = []
    for f in index.fields:
        # SearchField objects with vector_search_dimensions are vector fields
        dims = getattr(f, "vector_search_dimensions", None)
        if dims is not None and dims > 0:
            vector_fields.append(f.name)

    has_vector_search = (
        index.vector_search is not None
        and len(getattr(index.vector_search, "profiles", []) or []) > 0
    )

    summary = {
        "index_name": index.name,
        "field_count": len(index.fields),
        "field_names": field_names,
        "vector_field_count": len(vector_fields),
        "vector_fields": vector_fields,
        "has_vector_search": has_vector_search,
    }

    logger.info("Index validation: %s", summary)
    return summary