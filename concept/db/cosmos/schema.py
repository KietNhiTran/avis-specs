"""
Schema creation logic — creates the database and all containers.
"""

import logging

from azure.cosmos import CosmosClient, DatabaseProxy, PartitionKey
from azure.cosmos.exceptions import CosmosResourceExistsError

from containers import get_all_container_definitions
from models import ContainerDefinition

logger = logging.getLogger("cosmos-schema.schema")


def create_database(client: CosmosClient, database_name: str) -> DatabaseProxy:
    """Create the database if it does not exist.

    Args:
        client: Authenticated CosmosClient.
        database_name: Name of the database to create.

    Returns:
        A DatabaseProxy for the created/existing database.
    """
    try:
        database = client.create_database(id=database_name)
        logger.info("Created database '%s'", database_name)
    except CosmosResourceExistsError:
        database = client.get_database_client(database_name)
        logger.info("Database '%s' already exists", database_name)

    return database


def _build_indexing_policy(definition: ContainerDefinition) -> dict:
    """Convert a ContainerDefinition's indexing policy to the SDK dict format.

    Args:
        definition: Container definition with indexing policy.

    Returns:
        Dict suitable for the Cosmos DB SDK indexing_policy parameter.
    """
    policy = definition.indexing_policy
    result: dict = {
        "indexingMode": policy.indexing_mode,
        "automatic": policy.automatic,
        "includedPaths": policy.included_paths,
        "excludedPaths": policy.excluded_paths,
    }

    if policy.composite_indexes:
        result["compositeIndexes"] = policy.composite_indexes

    return result


def _build_unique_key_policy(definition: ContainerDefinition) -> dict | None:
    """Build unique key policy if unique keys are defined.

    Args:
        definition: Container definition with optional unique keys.

    Returns:
        Dict with uniqueKeys list, or None if no unique keys.
    """
    if not definition.unique_keys:
        return None

    return {
        "uniqueKeys": [
            {"paths": paths} for paths in definition.unique_keys
        ]
    }


def create_container(
    database: DatabaseProxy,
    definition: ContainerDefinition,
) -> None:
    """Create a single container from its definition.

    Args:
        database: The database proxy to create the container in.
        definition: The container specification.
    """
    partition_key = PartitionKey(path=definition.partition_key)
    indexing_policy = _build_indexing_policy(definition)
    unique_key_policy = _build_unique_key_policy(definition)

    kwargs: dict = {
        "id": definition.name,
        "partition_key": partition_key,
        "indexing_policy": indexing_policy,
    }

    if definition.default_ttl is not None:
        kwargs["default_ttl"] = definition.default_ttl

    if unique_key_policy is not None:
        kwargs["unique_key_policy"] = unique_key_policy

    try:
        database.create_container(**kwargs)
        ttl_label = f"{definition.default_ttl}s" if definition.default_ttl else "none"
        logger.info(
            "Created container '%s' (partition=%s, ttl=%s)",
            definition.name,
            definition.partition_key,
            ttl_label,
        )
    except CosmosResourceExistsError:
        logger.info("Container '%s' already exists — skipping", definition.name)


def create_all_containers(database: DatabaseProxy) -> None:
    """Create all AVIS Asia containers in the database.

    Args:
        database: The database proxy to create containers in.
    """
    definitions = get_all_container_definitions()
    logger.info("Creating %d containers…", len(definitions))

    for definition in definitions:
        create_container(database, definition)

    logger.info("All %d containers processed", len(definitions))