"""Unit tests for privacy-gating logic."""
from __future__ import annotations

import pytest

from avis_shared.models.matching_record import ConsentStatus
from market_agent.services.privacy_gate import gate_buyer_response, strip_buyer_pii


@pytest.fixture
def full_buyer() -> dict:
    """Buyer with all fields including PII."""
    return {
        "id": "buyer-001",
        "buyerId": "buyer-001",
        "buyerType": "mill",
        "name": "Nhà máy Thành Long",
        "nameEn": "Thanh Long Mill",
        "contactPhone": "0281234567",
        "contactEmail": "test@example.vn",
        "location": {"type": "Point", "coordinates": [105.72, 9.92]},
        "operatingRegions": ["VN-CT-codo"],
        "preferredVarieties": ["IR50404"],
        "capacityTonsPerMonth": 50,
    }


class TestStripBuyerPii:
    def test_removes_pii_fields(self, full_buyer):
        safe = strip_buyer_pii(full_buyer)
        assert "name" not in safe
        assert "nameEn" not in safe
        assert "contactPhone" not in safe
        assert "contactEmail" not in safe
        assert "location" not in safe

    def test_keeps_non_pii_fields(self, full_buyer):
        safe = strip_buyer_pii(full_buyer)
        assert safe["buyerId"] == "buyer-001"
        assert safe["buyerType"] == "mill"
        assert safe["operatingRegions"] == ["VN-CT-codo"]
        assert safe["capacityTonsPerMonth"] == 50


class TestGateBuyerResponse:
    @pytest.mark.parametrize(
        "state",
        [
            ConsentStatus.CRITERIA_GATHERING.value,
            ConsentStatus.MATCHING.value,
            ConsentStatus.CONSENT_REQUESTED.value,
            ConsentStatus.CONSENT_DENIED.value,
            ConsentStatus.EXPIRED.value,
        ],
    )
    def test_strips_pii_in_non_disclosure_states(self, full_buyer, state):
        """AC #7: No PII in non-disclosed states."""
        result = gate_buyer_response(full_buyer, state)
        assert "name" not in result
        assert "contactPhone" not in result
        assert "contactEmail" not in result
        assert "location" not in result

    def test_includes_pii_when_granted(self, full_buyer):
        """AC #8: Full details when consent granted."""
        result = gate_buyer_response(full_buyer, ConsentStatus.CONSENT_GRANTED.value)
        assert result["name"] == "Nhà máy Thành Long"
        assert result["contactPhone"] == "0281234567"
        assert result["contactEmail"] == "test@example.vn"
        assert "location" in result

    def test_includes_pii_when_disclosed(self, full_buyer):
        """AC #8: Full details when disclosed."""
        result = gate_buyer_response(full_buyer, ConsentStatus.DISCLOSED.value)
        assert result["name"] == "Nhà máy Thành Long"
        assert result["contactPhone"] == "0281234567"

    def test_returns_copy_not_original(self, full_buyer):
        """Ensure we don't mutate the original dict."""
        result = gate_buyer_response(full_buyer, ConsentStatus.DISCLOSED.value)
        result["buyerId"] = "tampered"
        assert full_buyer["buyerId"] == "buyer-001"
