"""Generate sample matching records with different consent states.

Creates 2+ records demonstrating consent-granted and consent-requested flows.
"""

from __future__ import annotations

from datetime import datetime, timezone

CONTAINER_NAME = "matching-records"

_NOW = datetime.now(timezone.utc).isoformat()


def generate() -> list[dict]:
    """Return at least 2 matching record documents."""
    return [
        {
            "id": "match-001-minh-thanhlong",
            "matchId": "match-001-minh-thanhlong",
            "farmerId": "farmer-001-minh",
            "buyerId": "buyer-001-thanhlong-mill",
            "regionId": "VN-CT-codo",
            "varietyCode": "IR50404",
            "varietyName": "IR 50404",
            "estimatedQuantityKg": 600,
            "proposedPricePerKgVnd": 8200,
            "matchScore": 0.82,
            "matchDimensions": {
                "price": 0.85,
                "speed": 0.70,
                "distance": 0.95,
                "relationship": 0.50,
                "cost": 0.80,
            },
            "consentStatus": "consent-granted",
            "farmerConsentStatus": "granted",
            "farmerConsentGrantedAt": "2026-04-11T08:30:00Z",
            "farmerConsentScope": ["name", "estimatedQuantityKg", "varietyName"],
            "consentGrantedAt": "2026-04-11T09:00:00Z",
            "farmerNotifiedAt": "2026-04-11T08:30:00Z",
            "buyerNotifiedAt": "2026-04-11T09:05:00Z",
            "status": "active",
            "createdAt": _NOW,
            "lastUpdated": _NOW,
        },
        {
            "id": "match-002-thanh-mekong",
            "matchId": "match-002-thanh-mekong",
            "farmerId": "farmer-006-thanh",
            "buyerId": "buyer-002-mekong-export",
            "regionId": "VN-AG-chaudoc",
            "varietyCode": "Jasmine85",
            "varietyName": "Jasmine 85",
            "estimatedQuantityKg": 900,
            "proposedPricePerKgVnd": 10500,
            "matchScore": 0.76,
            "matchDimensions": {
                "price": 0.70,
                "speed": 0.60,
                "distance": 0.80,
                "relationship": 0.85,
                "cost": 0.75,
            },
            "consentStatus": "consent-requested",
            "farmerConsentStatus": "granted",
            "farmerConsentGrantedAt": "2026-04-12T07:30:00Z",
            "farmerConsentScope": ["name", "estimatedQuantityKg", "varietyName"],
            "consentGrantedAt": None,
            "farmerNotifiedAt": "2026-04-12T07:36:00Z",
            "buyerNotifiedAt": None,
            "status": "pending-consent",
            "createdAt": _NOW,
            "lastUpdated": _NOW,
        },
        {
            "id": "match-003-binh-caolanh",
            "matchId": "match-003-binh-caolanh",
            "farmerId": "farmer-009-binh",
            "buyerId": "buyer-004-caolanh-wholesaler",
            "regionId": "VN-DT-caolanh",
            "varietyCode": "IR50404",
            "varietyName": "IR 50404",
            "estimatedQuantityKg": 2000,
            "proposedPricePerKgVnd": 8000,
            "matchScore": 0.88,
            "matchDimensions": {
                "price": 0.90,
                "speed": 0.85,
                "distance": 0.95,
                "relationship": 0.60,
                "cost": 0.90,
            },
            "consentStatus": "consent-granted",
            "farmerConsentStatus": "granted",
            "farmerConsentGrantedAt": "2026-04-15T09:30:00Z",
            "farmerConsentScope": ["name", "estimatedQuantityKg", "varietyName"],
            "consentGrantedAt": "2026-04-15T10:00:00Z",
            "farmerNotifiedAt": "2026-04-15T09:30:00Z",
            "buyerNotifiedAt": "2026-04-15T10:05:00Z",
            "status": "active",
            "createdAt": _NOW,
            "lastUpdated": _NOW,
        },
    ]
