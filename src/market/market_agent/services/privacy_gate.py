"""Privacy-gating logic for buyer-seller matching.

Strips buyer-identifying information (PII) from responses unless the
consent state permits disclosure.
"""
from __future__ import annotations

from typing import Any

from avis_shared.models.matching_record import ConsentStatus


# States in which buyer PII may be included in responses
_DISCLOSURE_STATES = frozenset({
    ConsentStatus.CONSENT_GRANTED.value,
    ConsentStatus.DISCLOSED.value,
})

# Fields that are considered buyer PII and must be stripped
_PII_FIELDS = frozenset({
    "name",
    "nameEn",
    "contactPhone",
    "contactEmail",
    "location",
})


def strip_buyer_pii(buyer: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of *buyer* with all PII fields removed."""
    return {k: v for k, v in buyer.items() if k not in _PII_FIELDS}


def gate_buyer_response(
    buyer: dict[str, Any],
    consent_status: str,
) -> dict[str, Any]:
    """Return buyer data appropriate for the current consent state.

    If consent has been granted or the match is disclosed, the full buyer
    profile is returned.  Otherwise, PII fields are stripped.
    """
    if consent_status in _DISCLOSURE_STATES:
        return dict(buyer)
    return strip_buyer_pii(buyer)
