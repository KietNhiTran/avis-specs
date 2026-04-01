"""Service for matching activity queries — buyer details anonymized."""

import logging

from app.clients.cosmos_client import query_items
from app.models.matching import MatchRecord, MatchingSummary

logger = logging.getLogger(__name__)

CONTAINER_NAME = "matching-records"


def get_matching_summary(max_items: int = 50) -> MatchingSummary:
    """
    Query matching records with anonymized buyer information.

    Buyer IDs, names, and contact details are never included in the response.
    Only statistical data is returned.
    """
    query = (
        "SELECT c.id, c.farmerId, c.cropType, c.quantity, "
        "c.matchScore, c.consentStatus, c.createdAt, c.updatedAt "
        "FROM c ORDER BY c._ts DESC"
    )

    items = query_items(
        container_name=CONTAINER_NAME,
        query=query,
        max_items=max_items,
    )

    matches = []
    active = 0
    consent_granted = 0
    consent_pending = 0
    consent_denied = 0
    total_score = 0.0
    scored_count = 0

    for item in items:
        record = MatchRecord(
            id=item.get("id", ""),
            farmerId=item.get("farmerId", ""),
            cropType=item.get("cropType"),
            quantity=item.get("quantity"),
            matchScore=item.get("matchScore"),
            consentStatus=item.get("consentStatus"),
            createdAt=item.get("createdAt"),
            updatedAt=item.get("updatedAt"),
        )
        matches.append(record)

        status = record.consentStatus or ""
        if status == "pending":
            consent_pending += 1
            active += 1
        elif status == "granted":
            consent_granted += 1
        elif status == "denied":
            consent_denied += 1

        if record.matchScore is not None:
            total_score += record.matchScore
            scored_count += 1

    avg_score = round(total_score / scored_count, 2) if scored_count > 0 else 0.0

    return MatchingSummary(
        total=len(matches),
        active=active,
        consent_granted=consent_granted,
        consent_pending=consent_pending,
        consent_denied=consent_denied,
        avg_match_score=avg_score,
        matches=matches,
    )