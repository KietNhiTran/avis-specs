"""Shared test fixtures for the Market Agent test suite."""
from __future__ import annotations

import pytest

from avis_shared.models.matching_record import (
    ConsentStatus,
    CriteriaWeights,
    MatchDimensions,
    MatchingRecord,
)


@pytest.fixture
def sample_buyer_mill() -> dict:
    """Buyer profile: local mill, high price preference."""
    return {
        "id": "buyer-001-thanhlong-mill",
        "buyerId": "buyer-001-thanhlong-mill",
        "regionId": "VN-CT-codo",
        "name": "Nhà máy xay xát Thành Long",
        "nameEn": "Thanh Long Rice Mill",
        "buyerType": "mill",
        "contactPhone": "0281234567",
        "contactEmail": "thanhlong.mill@example.vn",
        "location": {"type": "Point", "coordinates": [105.72, 9.92]},
        "operatingRegions": ["VN-CT-codo", "VN-CT-thotnot"],
        "preferredVarieties": ["IR50404", "OM18"],
        "capacityTonsPerMonth": 50,
        "matchingPreferences": {
            "price": 0.8,
            "speed": 0.5,
            "distance": 0.7,
            "relationship": 0.3,
            "cost": 0.6,
        },
        "consentDefaults": {
            "willingToShareContact": True,
            "responseWindowHours": 24,
        },
    }


@pytest.fixture
def sample_buyer_exporter() -> dict:
    """Buyer profile: exporter, high relationship + cost preference."""
    return {
        "id": "buyer-002-mekong-export",
        "buyerId": "buyer-002-mekong-export",
        "regionId": "VN-AG-chaudoc",
        "name": "Công ty Xuất khẩu Gạo Mekong",
        "nameEn": "Mekong Rice Export Co.",
        "buyerType": "exporter",
        "contactPhone": "0296543210",
        "contactEmail": "mekong.export@example.vn",
        "location": {"type": "Point", "coordinates": [105.14, 10.72]},
        "operatingRegions": ["VN-AG-chaudoc", "VN-DT-caolanh", "VN-CT-codo"],
        "preferredVarieties": ["ST25", "Jasmine85"],
        "capacityTonsPerMonth": 200,
        "matchingPreferences": {
            "price": 0.6,
            "speed": 0.3,
            "distance": 0.4,
            "relationship": 0.7,
            "cost": 0.9,
        },
        "consentDefaults": {
            "willingToShareContact": True,
            "responseWindowHours": 48,
        },
    }


@pytest.fixture
def sample_buyer_wholesaler() -> dict:
    """Buyer profile: wholesaler, high price + speed preference."""
    return {
        "id": "buyer-004-caolanh-wholesaler",
        "buyerId": "buyer-004-caolanh-wholesaler",
        "regionId": "VN-DT-caolanh",
        "name": "Đại lý Gạo Cao Lãnh",
        "nameEn": "Cao Lanh Rice Wholesaler",
        "buyerType": "wholesaler",
        "contactPhone": "0277890123",
        "contactEmail": "caolanh.wholesale@example.vn",
        "location": {"type": "Point", "coordinates": [105.65, 10.48]},
        "operatingRegions": ["VN-DT-caolanh", "VN-AG-chaudoc"],
        "preferredVarieties": ["IR50404", "Jasmine85", "ST25"],
        "capacityTonsPerMonth": 80,
        "matchingPreferences": {
            "price": 0.9,
            "speed": 0.7,
            "distance": 0.5,
            "relationship": 0.4,
            "cost": 0.8,
        },
        "consentDefaults": {
            "willingToShareContact": False,
            "responseWindowHours": 24,
        },
    }


@pytest.fixture
def equal_weights() -> CriteriaWeights:
    """All criteria weighted equally."""
    return CriteriaWeights(
        price=0.5, speed=0.5, distance=0.5, relationship=0.5, cost=0.5
    )


@pytest.fixture
def price_only_weights() -> CriteriaWeights:
    """All weight on price criterion."""
    return CriteriaWeights(
        price=1.0, speed=0.0, distance=0.0, relationship=0.0, cost=0.0
    )


@pytest.fixture
def distance_only_weights() -> CriteriaWeights:
    """All weight on distance criterion."""
    return CriteriaWeights(
        price=0.0, speed=0.0, distance=1.0, relationship=0.0, cost=0.0
    )


@pytest.fixture
def zero_weights() -> CriteriaWeights:
    """All weights zero."""
    return CriteriaWeights(
        price=0.0, speed=0.0, distance=0.0, relationship=0.0, cost=0.0
    )


@pytest.fixture
def sample_matching_record_gathering() -> MatchingRecord:
    """Matching record in criteria-gathering state."""
    return MatchingRecord(
        id="match-test-001",
        matchId="match-test-001",
        farmerId="farmer-001-minh",
        regionId="VN-CT-codo",
        consentStatus=ConsentStatus.CRITERIA_GATHERING.value,
        createdAt="2026-04-27T00:00:00Z",
        lastUpdated="2026-04-27T00:00:00Z",
    )


@pytest.fixture
def sample_matching_record_requested() -> MatchingRecord:
    """Matching record in consent-requested state with ranked buyers."""
    return MatchingRecord(
        id="match-test-002",
        matchId="match-test-002",
        farmerId="farmer-001-minh",
        buyerId="buyer-001-thanhlong-mill",
        regionId="VN-CT-codo",
        matchScore=0.85,
        rankedBuyers=[
            {"buyerId": "buyer-001-thanhlong-mill", "compositeScore": 0.85},
            {"buyerId": "buyer-002-mekong-export", "compositeScore": 0.72},
            {"buyerId": "buyer-004-caolanh-wholesaler", "compositeScore": 0.68},
        ],
        currentBuyerIndex=0,
        consentStatus=ConsentStatus.CONSENT_REQUESTED.value,
        consentRequestedAt="2026-04-27T00:00:00+00:00",
        farmerConsentStatus="granted",
        farmerConsentGrantedAt="2026-04-27T00:00:00+00:00",
        farmerConsentScope=["name", "estimatedQuantityKg", "varietyName"],
        createdAt="2026-04-27T00:00:00Z",
        lastUpdated="2026-04-27T00:00:00Z",
    )
