"""Unit tests for the consent state machine."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from avis_shared.models.matching_record import ConsentStatus, MatchingRecord
from market_agent.services.consent_machine import (
    FARMER_CONSENT_SCOPE,
    InvalidTransitionError,
    advance_to_next_buyer,
    can_transition,
    is_expired,
    record_farmer_consent,
    transition,
)


class TestCanTransition:
    def test_gathering_to_matching(self):
        assert can_transition(ConsentStatus.CRITERIA_GATHERING, ConsentStatus.MATCHING)

    def test_matching_to_requested(self):
        assert can_transition(ConsentStatus.MATCHING, ConsentStatus.CONSENT_REQUESTED)

    def test_requested_to_granted(self):
        assert can_transition(ConsentStatus.CONSENT_REQUESTED, ConsentStatus.CONSENT_GRANTED)

    def test_requested_to_denied(self):
        assert can_transition(ConsentStatus.CONSENT_REQUESTED, ConsentStatus.CONSENT_DENIED)

    def test_requested_to_expired(self):
        assert can_transition(ConsentStatus.CONSENT_REQUESTED, ConsentStatus.EXPIRED)

    def test_granted_to_disclosed(self):
        assert can_transition(ConsentStatus.CONSENT_GRANTED, ConsentStatus.DISCLOSED)

    def test_denied_to_matching(self):
        """After denial, return to matching for next buyer."""
        assert can_transition(ConsentStatus.CONSENT_DENIED, ConsentStatus.MATCHING)

    def test_expired_to_matching(self):
        """After expiry, return to matching for next buyer."""
        assert can_transition(ConsentStatus.EXPIRED, ConsentStatus.MATCHING)

    def test_disclosed_is_terminal(self):
        """Disclosed state has no valid transitions."""
        assert not can_transition(ConsentStatus.DISCLOSED, ConsentStatus.CRITERIA_GATHERING)
        assert not can_transition(ConsentStatus.DISCLOSED, ConsentStatus.MATCHING)

    def test_invalid_transition_gathering_to_granted(self):
        assert not can_transition(ConsentStatus.CRITERIA_GATHERING, ConsentStatus.CONSENT_GRANTED)

    def test_invalid_transition_matching_to_disclosed(self):
        assert not can_transition(ConsentStatus.MATCHING, ConsentStatus.DISCLOSED)


class TestTransition:
    def test_valid_transition_appends_audit(self, sample_matching_record_gathering):
        record = sample_matching_record_gathering
        assert len(record.consent_audit_trail) == 0
        record = transition(record, ConsentStatus.MATCHING, reason="test")
        assert len(record.consent_audit_trail) == 1
        assert record.consent_status == ConsentStatus.MATCHING.value
        assert record.consent_audit_trail[0].to_state == ConsentStatus.MATCHING.value

    def test_invalid_transition_raises(self, sample_matching_record_gathering):
        with pytest.raises(InvalidTransitionError):
            transition(
                sample_matching_record_gathering,
                ConsentStatus.DISCLOSED,
            )

    def test_consent_requested_sets_timestamp(self, sample_matching_record_gathering):
        record = transition(
            sample_matching_record_gathering, ConsentStatus.MATCHING
        )
        record = record_farmer_consent(record, granted=True)
        record = transition(record, ConsentStatus.CONSENT_REQUESTED)
        assert record.consent_requested_at is not None

    def test_consent_granted_sets_timestamp(self, sample_matching_record_requested):
        record = transition(
            sample_matching_record_requested,
            ConsentStatus.CONSENT_GRANTED,
            reason="buyer approved",
        )
        assert record.consent_granted_at is not None

    def test_full_happy_path(self, sample_matching_record_gathering):
        """Walk through the full bi-directional consent lifecycle."""
        record = sample_matching_record_gathering
        record = transition(record, ConsentStatus.MATCHING)
        record = record_farmer_consent(record, granted=True)
        record = transition(record, ConsentStatus.CONSENT_REQUESTED)
        record = transition(record, ConsentStatus.CONSENT_GRANTED)
        record = transition(record, ConsentStatus.DISCLOSED)
        assert record.consent_status == ConsentStatus.DISCLOSED.value
        # 4 state transitions + 1 farmer consent audit entry
        assert len(record.consent_audit_trail) == 5


class TestIsExpired:
    def test_not_expired_when_recent(self, sample_matching_record_requested):
        # Set consent_requested_at to now
        sample_matching_record_requested.consent_requested_at = (
            datetime.now(timezone.utc).isoformat()
        )
        assert not is_expired(sample_matching_record_requested)

    def test_expired_after_24_hours(self, sample_matching_record_requested):
        past = datetime.now(timezone.utc) - timedelta(hours=25)
        sample_matching_record_requested.consent_requested_at = past.isoformat()
        assert is_expired(sample_matching_record_requested)

    def test_not_expired_if_wrong_state(self, sample_matching_record_gathering):
        """Only consent-requested records can expire."""
        assert not is_expired(sample_matching_record_gathering)


class TestRecordFarmerConsent:
    def test_grant_sets_fields(self, sample_matching_record_gathering):
        record = record_farmer_consent(
            sample_matching_record_gathering, granted=True
        )
        assert record.farmer_consent_status == "granted"
        assert record.farmer_consent_granted_at is not None
        assert record.farmer_consent_scope == list(FARMER_CONSENT_SCOPE)
        assert len(record.consent_audit_trail) == 1
        assert record.consent_audit_trail[0].to_state == "farmer-consent-granted"

    def test_deny_sets_fields(self, sample_matching_record_gathering):
        record = record_farmer_consent(
            sample_matching_record_gathering, granted=False
        )
        assert record.farmer_consent_status == "denied"
        assert record.farmer_consent_granted_at is None
        assert record.farmer_consent_scope == []

    def test_custom_scope(self, sample_matching_record_gathering):
        record = record_farmer_consent(
            sample_matching_record_gathering,
            granted=True,
            scope=["name", "varietyName"],
        )
        assert record.farmer_consent_scope == ["name", "varietyName"]


class TestFarmerConsentGuard:
    def test_matching_to_requested_blocked_without_farmer_consent(
        self, sample_matching_record_gathering
    ):
        """Cannot request buyer consent if farmer hasn't consented."""
        record = transition(
            sample_matching_record_gathering, ConsentStatus.MATCHING
        )
        with pytest.raises(InvalidTransitionError, match="Farmer must grant consent"):
            transition(record, ConsentStatus.CONSENT_REQUESTED)

    def test_matching_to_requested_allowed_with_farmer_consent(
        self, sample_matching_record_gathering
    ):
        """Can request buyer consent once farmer has consented."""
        record = transition(
            sample_matching_record_gathering, ConsentStatus.MATCHING
        )
        record = record_farmer_consent(record, granted=True)
        record = transition(record, ConsentStatus.CONSENT_REQUESTED)
        assert record.consent_status == ConsentStatus.CONSENT_REQUESTED.value


class TestAdvanceToNextBuyer:
    def test_advances_to_next(self, sample_matching_record_requested):
        # Deny first, then advance
        record = transition(
            sample_matching_record_requested,
            ConsentStatus.CONSENT_DENIED,
            reason="test deny",
        )
        record = advance_to_next_buyer(record)
        assert record.current_buyer_index == 1
        assert record.buyer_id == "buyer-002-mekong-export"
        assert record.consent_status == ConsentStatus.MATCHING.value

    def test_no_more_buyers(self, sample_matching_record_requested):
        """When at the last buyer, advance does not change state."""
        record = sample_matching_record_requested
        record.current_buyer_index = 2  # Last buyer
        record = transition(record, ConsentStatus.CONSENT_DENIED)
        original_status = record.consent_status
        record = advance_to_next_buyer(record)
        assert record.current_buyer_index == 2  # unchanged
        assert record.consent_status == original_status
