"""Converts IndexSchema domain models into Azure Search SDK objects.

This module is the single mapping layer between our domain model (src.models)
and the Azure SDK types (azure.search.documents.indexes.models). No other
module should import Azure SDK index model types directly.
"""

import logging
from typing import Union

from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration,
    HnswParameters,
    SearchableField,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SimpleField,
    VectorSearch,
    VectorSearchProfile,
)

from src.models import FieldDefinition, IndexSchema

logger = logging.getLogger(__name__)


def _build_vector_search(schema: IndexSchema) -> VectorSearch:
    """Build vector search configuration with HNSW algorithm and cosine similarity.

    HNSW parameters tuned for the prototype:
      - m=4: graph connectivity (lower = smaller index, slightly less recall)
      - efConstruction=400: build-time quality (higher = better recall, slower indexing)
      - efSearch=500: query-time quality (higher = better recall, slower queries)
      - metric=cosine: standard for text-embedding-ada-002
    """
    return VectorSearch(
        algorithms=[
            HnswAlgorithmConfiguration(
                name=schema.vector_algorithm_name,
                parameters=HnswParameters(
                    m=4,
                    ef_construction=400,
                    ef_search=500,
                    metric="cosine",
                ),
            ),
        ],
        profiles=[
            VectorSearchProfile(
                name=schema.vector_profile_name,
                algorithm_configuration_name=schema.vector_algorithm_name,
            ),
        ],
    )


def _build_vector_field(field_def: FieldDefinition) -> SearchField:
    """Build a vector search field with dimensions and profile assignment."""
    return SearchField(
        name=field_def.name,
        type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
        searchable=True,
        vector_search_dimensions=field_def.vector_dimensions,
        vector_search_profile_name=field_def.vector_profile_name,
    )


def _build_searchable_field(field_def: FieldDefinition) -> SearchableField:
    """Build a full-text searchable field with optional analyzer."""
    return SearchableField(
        name=field_def.name,
        type=field_def.field_type,
        filterable=field_def.filterable,
        sortable=field_def.sortable,
        facetable=field_def.facetable,
        analyzer_name=field_def.analyzer_name,
    )


def _build_simple_field(field_def: FieldDefinition) -> SimpleField:
    """Build a non-searchable simple field (key, filter-only, facet-only)."""
    return SimpleField(
        name=field_def.name,
        type=field_def.field_type,
        key=field_def.is_key,
        filterable=field_def.filterable,
        sortable=field_def.sortable,
        facetable=field_def.facetable,
    )


def _build_field(
    field_def: FieldDefinition,
) -> Union[SearchField, SearchableField, SimpleField]:
    """Route a field definition to the appropriate SDK builder.

    Priority: vector fields > searchable text fields > simple fields.
    """
    if field_def.vector_dimensions is not None:
        return _build_vector_field(field_def)
    if field_def.searchable:
        return _build_searchable_field(field_def)
    return _build_simple_field(field_def)


def build_search_index(schema: IndexSchema) -> SearchIndex:
    """Convert an IndexSchema domain model into an Azure SDK SearchIndex.

    This is the single point where our domain model maps to the Azure SDK.
    All field definitions and vector configuration are assembled here.
    """
    fields = [_build_field(f) for f in schema.fields]
    vector_search = _build_vector_search(schema)

    index = SearchIndex(
        name=schema.index_name,
        fields=fields,
        vector_search=vector_search,
    )

    logger.info(
        "Built SearchIndex: name=%s, total_fields=%d, vector_profiles=%d, algorithms=%d",
        index.name,
        len(index.fields),
        len(vector_search.profiles),
        len(vector_search.algorithms),
    )
    return index