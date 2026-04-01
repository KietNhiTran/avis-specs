"""Entry point for AI Search index schema deployment.

Creates or updates the rice-knowledge index on Azure AI Search using
managed identity authentication. This is a run-once deployment tool,
not a long-running service.

Usage:
    python -m src.main

Environment variables:
    AI_SEARCH_ENDPOINT  - Azure AI Search endpoint URL (required)
    AI_SEARCH_INDEX_NAME - Index name (default: rice-knowledge)
    AZURE_CLIENT_ID     - User-assigned MI client ID (optional, for Azure)
    LOG_LEVEL           - Logging level (default: INFO)
"""

import json
import logging
import sys

from src.config import load_settings
from src.identity import get_credential
from src.index_builder import build_search_index
from src.schema import build_rice_knowledge_schema
from src.search_client import (
    create_index_client,
    create_or_update_index,
    get_existing_index,
    validate_index,
)


def configure_logging(level: str) -> None:
    """Configure structured logging output."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
        stream=sys.stderr,
    )
    # Suppress noisy Azure SDK HTTP-level logs
    logging.getLogger("azure.core.pipeline.policies.http_logging_policy").setLevel(
        logging.WARNING
    )
    logging.getLogger("azure.identity").setLevel(logging.WARNING)


def run() -> dict:
    """Execute the index schema deployment. Returns a validation summary dict."""
    settings = load_settings()
    configure_logging(settings.log_level)

    logger = logging.getLogger(__name__)
    logger.info("=== AI Search Index Schema Deployment ===")
    logger.info("Endpoint: %s", settings.ai_search_endpoint)
    logger.info("Index name: %s", settings.ai_search_index_name)
    logger.info("Vector dimensions: %d", settings.vector_dimensions)

    # Step 1: Build schema from architecture specification
    logger.info("Step 1/4: Building index schema...")
    schema = build_rice_knowledge_schema(
        index_name=settings.ai_search_index_name,
        vector_dimensions=settings.vector_dimensions,
        vector_algorithm_name=settings.vector_algorithm_name,
        vector_profile_name=settings.vector_profile_name,
    )

    # Step 2: Convert domain model to Azure SDK SearchIndex
    logger.info("Step 2/4: Converting to Azure SDK index model...")
    search_index = build_search_index(schema)

    # Step 3: Authenticate and deploy
    logger.info("Step 3/4: Authenticating and deploying index...")
    credential = get_credential()
    client = create_index_client(
        endpoint=settings.ai_search_endpoint,
        credential=credential,
    )

    existing = get_existing_index(client, settings.ai_search_index_name)
    if existing:
        logger.info("Index exists — updating schema (idempotent)")
    else:
        logger.info("Index not found — creating new index")

    create_or_update_index(client, search_index)

    # Step 4: Validate
    logger.info("Step 4/4: Validating deployed index...")
    summary = validate_index(client, settings.ai_search_index_name)

    logger.info("=== Deployment completed successfully ===")
    return summary


def main() -> None:
    """CLI entry point with structured error handling."""
    logger = logging.getLogger(__name__)
    try:
        summary = run()
        # Write summary to stdout (stderr has logs) for machine consumption
        print(json.dumps(summary, indent=2))
        sys.exit(0)
    except Exception as e:
        logger.error("Index deployment failed: %s", e, exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()