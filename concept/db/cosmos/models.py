"""
Container definitions for the AVIS Asia Cosmos DB schema.

Each ContainerDefinition describes one Cosmos DB container including
its name, partition key, optional TTL, and indexing policy.
"""

from pydantic import BaseModel


class IndexingPolicy(BaseModel):
    """Cosmos DB container indexing policy."""

    indexing_mode: str = "consistent"
    automatic: bool = True
    included_paths: list[dict[str, str]] = [{"path": "/*"}]
    excluded_paths: list[dict[str, str]] = [{"path": '/"_etag"/?'}]
    composite_indexes: list[list[dict[str, str]]] = []


class ContainerDefinition(BaseModel):
    """Definition of a single Cosmos DB container."""

    name: str
    partition_key: str
    default_ttl: int | None = None
    indexing_policy: IndexingPolicy = IndexingPolicy()
    unique_keys: list[list[str]] = []