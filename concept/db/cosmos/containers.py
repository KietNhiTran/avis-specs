"""
Container definitions for all AVIS Asia collections.

Each function returns a ContainerDefinition with the container's
partition key, TTL, and indexing policy. Partition keys are chosen
based on query patterns documented in the architecture.
"""

from models import ContainerDefinition, IndexingPolicy


def farmer_profiles_definition() -> ContainerDefinition:
    """Farmer profiles — persistent, partitioned by farmerId.

    Query patterns:
        - Point reads by farmerId (voice gateway, orchestrator)
        - List all farmers (dashboard, data generator)
    """
    return ContainerDefinition(
        name="farmer-profiles",
        partition_key="/farmerId",
        default_ttl=None,  # Persistent
        indexing_policy=IndexingPolicy(
            included_paths=[{"path": "/*"}],
            excluded_paths=[
                {"path": '/"_etag"/?'},
                {"path": "/voiceprintId/?"},  # Not queried directly
            ],
        ),
    )


def buyer_profiles_definition() -> ContainerDefinition:
    """Buyer profiles — persistent, partitioned by buyerId.

    Query patterns:
        - Point reads by buyerId (market agent)
        - Filter by cropType and regionId (market agent matching)
    """
    return ContainerDefinition(
        name="buyer-profiles",
        partition_key="/buyerId",
        default_ttl=None,  # Persistent
        indexing_policy=IndexingPolicy(
            included_paths=[{"path": "/*"}],
            excluded_paths=[{"path": '/"_etag"/?'}],
            composite_indexes=[
                [
                    {"path": "/cropType", "order": "ascending"},
                    {"path": "/regionId", "order": "ascending"},
                ]
            ],
        ),
    )


def conversations_definition() -> ContainerDefinition:
    """Conversations — 30-day TTL, partitioned by farmerId.

    Query patterns:
        - Point reads by farmerId + sessionId (orchestrator)
        - List recent conversations per farmer (orchestrator, dashboard)
        - Cross-partition query for conversation metadata (dashboard)
    """
    return ContainerDefinition(
        name="conversations",
        partition_key="/farmerId",
        default_ttl=2592000,  # 30 days in seconds
        indexing_policy=IndexingPolicy(
            included_paths=[{"path": "/*"}],
            excluded_paths=[
                {"path": '/"_etag"/?'},
                {"path": "/turns/*/content/?"},  # Large text, not queried
            ],
            composite_indexes=[
                [
                    {"path": "/farmerId", "order": "ascending"},
                    {"path": "/createdAt", "order": "descending"},
                ]
            ],
        ),
    )


def matching_records_definition() -> ContainerDefinition:
    """Matching records — 30-day TTL, partitioned by farmerId.

    Query patterns:
        - Point reads by farmerId + matchId (market agent)
        - Filter by consentStatus (market agent consent flow)
        - List matches per farmer (dashboard)
    """
    return ContainerDefinition(
        name="matching-records",
        partition_key="/farmerId",
        default_ttl=2592000,  # 30 days in seconds
        indexing_policy=IndexingPolicy(
            included_paths=[{"path": "/*"}],
            excluded_paths=[{"path": '/"_etag"/?'}],
            composite_indexes=[
                [
                    {"path": "/farmerId", "order": "ascending"},
                    {"path": "/createdAt", "order": "descending"},
                ],
                [
                    {"path": "/consentStatus", "order": "ascending"},
                    {"path": "/createdAt", "order": "descending"},
                ],
            ],
        ),
    )


def alert_records_definition() -> ContainerDefinition:
    """Alert records — 90-day TTL, partitioned by regionId.

    Query patterns:
        - Filter by regionId + severity (climate agent, dashboard)
        - Filter by reviewRequired status (dashboard ops review)
        - Cross-partition query for recent alerts (dashboard)
    """
    return ContainerDefinition(
        name="alert-records",
        partition_key="/regionId",
        default_ttl=7776000,  # 90 days in seconds
        indexing_policy=IndexingPolicy(
            included_paths=[{"path": "/*"}],
            excluded_paths=[{"path": '/"_etag"/?'}],
            composite_indexes=[
                [
                    {"path": "/regionId", "order": "ascending"},
                    {"path": "/severity", "order": "ascending"},
                    {"path": "/createdAt", "order": "descending"},
                ],
                [
                    {"path": "/reviewRequired", "order": "ascending"},
                    {"path": "/createdAt", "order": "descending"},
                ],
            ],
        ),
    )


def agent_registry_definition() -> ContainerDefinition:
    """Agent registry — persistent, partitioned by agentId.

    Query patterns:
        - Point reads by agentId (orchestrator discovery)
        - List all agents with status filter (orchestrator, dashboard)
    """
    return ContainerDefinition(
        name="agent-registry",
        partition_key="/agentId",
        default_ttl=None,  # Persistent
        indexing_policy=IndexingPolicy(
            included_paths=[{"path": "/*"}],
            excluded_paths=[{"path": '/"_etag"/?'}],
        ),
        unique_keys=[["/agentId"]],
    )


def get_all_container_definitions() -> list[ContainerDefinition]:
    """Return all container definitions in creation order."""
    return [
        farmer_profiles_definition(),
        buyer_profiles_definition(),
        conversations_definition(),
        matching_records_definition(),
        alert_records_definition(),
        agent_registry_definition(),
    ]