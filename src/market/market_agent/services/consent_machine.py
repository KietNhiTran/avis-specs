"""Consent state machine for buyer-seller matching.

Enforces valid state transitions and persists audit trail entries.
Supports bi-directional consent: farmer consents to share their info
with the buyer, and buyer consents to share their contact details
with the farmer.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from avis_shared.models.matching_record import (
    ConsentAuditEntry,
    ConsentStatus,
    CONSENT_TRANSITIONS,
    MatchingRecord,
)

# Default scope of farmer data shared with buyers
FARMER_CONSENT_SCOPE = ["name", "estimatedQuantityKg", "varietyName"]


class InvalidTransitionError(Exception):
    """Raised when a consent state transition is not allowed."""


def can_transition(current: ConsentStatus, target: ConsentStatus) -> bool:
    """Check whether transitioning from *current* to *target* is allowed."""
    return target in CONSENT_TRANSITIONS.get(current, [])


def transition(
    record: MatchingRecord,
    target: ConsentStatus,
    *,
    reason: str = "",
) -> MatchingRecord:
    """Advance the consent state on *record* and append an audit entry.

    Raises ``InvalidTransitionError`` if the transition is not permitted.
    The ``matching → consent-requested`` transition additionally requires
    the farmer to have granted consent (``farmerConsentStatus == "granted"``).
    Returns the mutated record (same object, not a copy).
    """
    current = ConsentStatus(record.consent_status)
    if not can_transition(current, target):
        raise InvalidTransitionError(
            f"Cannot transition from {current.value!r} to {target.value!r}"
        )

    # Guard: farmer must consent before we contact the buyer
    if (
        current == ConsentStatus.MATCHING
        and target == ConsentStatus.CONSENT_REQUESTED
        and record.farmer_consent_status != "granted"
    ):
        raise InvalidTransitionError(
            "Farmer must grant consent before requesting buyer consent"
        )

    now = datetime.now(timezone.utc).isoformat()

    audit = ConsentAuditEntry(
        fromState=current.value,
        toState=target.value,
        timestamp=now,
        reason=reason,
    )
    record.consent_audit_trail.append(audit)
    record.consent_status = target.value
    record.last_updated = now

    if target == ConsentStatus.CONSENT_REQUESTED:
        record.consent_requested_at = now
    elif target == ConsentStatus.CONSENT_GRANTED:
        record.consent_granted_at = now

    return record


def is_expired(record: MatchingRecord, *, expiry_hours: int = 24) -> bool:
    """Check whether a consent-requested record has expired."""
    if record.consent_status != ConsentStatus.CONSENT_REQUESTED.value:
        return False
    if not record.consent_requested_at:
        return False
    requested = datetime.fromisoformat(record.consent_requested_at)
    return datetime.now(timezone.utc) > requested + timedelta(hours=expiry_hours)


def record_farmer_consent(
    record: MatchingRecord,
    *,
    granted: bool,
    scope: list[str] | None = None,
    reason: str = "",
) -> MatchingRecord:
    """Record the farmer's consent to share their information with buyers.

    Parameters
    ----------
    record:
        The matching record to update.
    granted:
        Whether the farmer granted consent.
    scope:
        List of farmer data fields the farmer agrees to share.
        Defaults to :data:`FARMER_CONSENT_SCOPE`.
    reason:
        Free-text reason for the audit trail.
    """
    now = datetime.now(timezone.utc).isoformat()

    status = "granted" if granted else "denied"
    record.farmer_consent_status = status

    if granted:
        record.farmer_consent_granted_at = now
        record.farmer_consent_scope = scope or list(FARMER_CONSENT_SCOPE)

    audit = ConsentAuditEntry(
        fromState=f"farmer-consent-pending",
        toState=f"farmer-consent-{status}",
        timestamp=now,
        reason=reason or f"Farmer {'granted' if granted else 'denied'} consent to share info",
    )
    record.consent_audit_trail.append(audit)
    record.last_updated = now

    return record


def advance_to_next_buyer(record: MatchingRecord) -> MatchingRecord:
    """Move to the next ranked buyer after denial or expiry.

    Increments ``current_buyer_index`` and resets consent state to
    ``matching`` for the new buyer, or keeps current state if there
    are no more buyers.  The agent will request buyer consent when the
    farmer confirms they want to proceed.
    """
    next_idx = record.current_buyer_index + 1
    if next_idx >= len(record.ranked_buyers):
        return record  # no more buyers available

    record.current_buyer_index = next_idx
    new_buyer = record.ranked_buyers[next_idx]
    record.buyer_id = new_buyer.get("buyerId", "")
    record.match_score = new_buyer.get("compositeScore", 0.0)

    # Reset to matching — agent will request buyer consent when farmer is ready
    record = transition(
        record, ConsentStatus.MATCHING,
        reason=f"Advanced to next buyer: {record.buyer_id}",
    )
    return record
