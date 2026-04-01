"""Data models for the AI Search index schema definition.

These are domain models independent of the Azure SDK — the index_builder
module handles the mapping to SDK types.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class FieldDefinition:
    """Represents a single field in the search index."""

    name: str
    field_type: str
    searchable: bool = False
    filterable: bool = False
    sortable: bool = False
    facetable: bool = False
    is_key: bool = False
    analyzer_name: Optional[str] = None
    vector_dimensions: Optional[int] = None
    vector_profile_name: Optional[str] = None


@dataclass(frozen=True)
class IndexSchema:
    """Complete index schema definition with vector search configuration."""

    index_name: str
    fields: list[FieldDefinition] = field(default_factory=list)
    vector_algorithm_name: str = "hnsw-algorithm"
    vector_profile_name: str = "hnsw-vector-profile"
    vector_dimensions: int = 1536