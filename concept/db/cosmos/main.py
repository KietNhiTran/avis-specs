"""
AVIS Asia — Cosmos DB Schema Provisioner

Creates the 'avis-db' database and all containers with partition keys,
TTL policies, and indexing policies in the Cosmos DB account
'zd-cosmos-avis-dev-ase'.

Authentication: DefaultAzureCredential (user-assigned managed identity
in Azure, developer credentials locally).
"""

import logging
import sys

from config import get_settings
from identity import get_credential
from schema import create_database, create_all_containers
from cosmos_client import get_cosmos_client

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("cosmos-schema")


def main() -> None:
    """Entry point: create database and all containers."""
    settings = get_settings()
    logger.info("Cosmos DB Schema Provisioner starting")
    logger.info("Endpoint: %s", settings.cosmos_endpoint)
    logger.info("Database: %s", settings.cosmos_database)

    credential = get_credential(settings.azure_client_id)
    client = get_cosmos_client(settings.cosmos_endpoint, credential)

    database = create_database(client, settings.cosmos_database)
    logger.info("Database '%s' ready", settings.cosmos_database)

    create_all_containers(database)
    logger.info("All containers created successfully")

    logger.info("Cosmos DB schema provisioning complete")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logger.exception("Schema provisioning failed")
        sys.exit(1)