"""AI Search index schema definition for the rice-knowledge index.

Defines all fields, vector configuration, and scoring profiles based on the
AVIS Asia architecture specification. This is the authoritative schema —
the Data Generator (Stage 10+) must produce documents matching these fields.

Fields per architecture spec:
  - id: Document ID (key)
  - title: Document title (searchable, filterable)
  - content: Full text content (searchable, BM25 keyword search)
  - contentVector: 1536-dim embedding (HNSW cosine similarity)
  - source: FAO/IRRI source reference (filterable, facetable)
  - category: climate | agronomy | market | pest-management (filterable, facetable)
  - language: en | vi (filterable, facetable)
  - cropType: rice (filterable, facetable)
"""

import logging

from src.models import FieldDefinition, IndexSchema

logger = logging.getLogger(__name__)


def build_rice_knowledge_schema(
    index_name: str = "rice-knowledge",
    vector_dimensions: int = 1536,
    vector_algorithm_name: str = "hnsw-algorithm",
    vector_profile_name: str = "hnsw-vector-profile",
) -> IndexSchema:
    """Build the rice-knowledge index schema from the architecture specification.

    Returns an IndexSchema domain model that can be converted to an Azure SDK
    SearchIndex via the index_builder module.
    """
    fields = [
        FieldDefinition(
            name="id",
            field_type="Edm.String",
            is_key=True,
            filterable=True,
            sortable=True,
        ),
        FieldDefinition(
            name="title",
            field_type="Edm.String",
            searchable=True,
            filterable=True,
            sortable=True,
            analyzer_name="en.microsoft",
        ),
        FieldDefinition(
            name="content",
            field_type="Edm.String",
            searchable=True,
            analyzer_name="en.microsoft",
        ),
        FieldDefinition(
            name="contentVector",
            field_type="Collection(Edm.Single)",
            searchable=True,
            vector_dimensions=vector_dimensions,
            vector_profile_name=vector_profile_name,
        ),
        FieldDefinition(
            name="source",
            field_type="Edm.String",
            filterable=True,
            facetable=True,
        ),
        FieldDefinition(
            name="category",
            field_type="Edm.String",
            filterable=True,
            facetable=True,
        ),
        FieldDefinition(
            name="language",
            field_type="Edm.String",
            filterable=True,
            facetable=True,
        ),
        FieldDefinition(
            name="cropType",
            field_type="Edm.String",
            filterable=True,
            facetable=True,
        ),
    ]

    schema = IndexSchema(
        index_name=index_name,
        fields=fields,
        vector_algorithm_name=vector_algorithm_name,
        vector_profile_name=vector_profile_name,
        vector_dimensions=vector_dimensions,
    )

    logger.info(
        "Built index schema: name=%s, fields=%d, vector_dims=%d",
        schema.index_name,
        len(schema.fields),
        schema.vector_dimensions,
    )
    return schema