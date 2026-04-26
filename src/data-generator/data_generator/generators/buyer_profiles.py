"""Generate buyer profiles with matching preferences and consent defaults.

Creates 5+ buyer profiles across different buyer types (wholesaler, mill,
exporter, cooperative) with regionId and weighted matching preferences.
"""

from __future__ import annotations

from datetime import datetime, timezone

CONTAINER_NAME = "buyer-profiles"

_NOW = datetime.now(timezone.utc).isoformat()


def generate() -> list[dict]:
    """Return at least 5 buyer profile documents."""
    return [
        {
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
            "createdAt": _NOW,
            "lastUpdated": _NOW,
        },
        {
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
            "createdAt": _NOW,
            "lastUpdated": _NOW,
        },
        {
            "id": "buyer-003-binhdai-coop",
            "buyerId": "buyer-003-binhdai-coop",
            "regionId": "VN-BT-binhdai",
            "name": "Hợp tác xã Nông nghiệp Bình Đại",
            "nameEn": "Binh Dai Agricultural Cooperative",
            "buyerType": "cooperative",
            "contactPhone": "0275678901",
            "contactEmail": "binhdai.coop@example.vn",
            "location": {"type": "Point", "coordinates": [106.62, 10.20]},
            "operatingRegions": ["VN-BT-binhdai"],
            "preferredVarieties": ["OM18", "Nang Hoa 9"],
            "capacityTonsPerMonth": 30,
            "matchingPreferences": {
                "price": 0.5,
                "speed": 0.6,
                "distance": 0.9,
                "relationship": 0.8,
                "cost": 0.4,
            },
            "consentDefaults": {
                "willingToShareContact": True,
                "responseWindowHours": 24,
            },
            "createdAt": _NOW,
            "lastUpdated": _NOW,
        },
        {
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
            "createdAt": _NOW,
            "lastUpdated": _NOW,
        },
        {
            "id": "buyer-005-thotnot-mill",
            "buyerId": "buyer-005-thotnot-mill",
            "regionId": "VN-CT-thotnot",
            "name": "Nhà máy Gạo Thốt Nốt",
            "nameEn": "Thot Not Rice Mill",
            "buyerType": "mill",
            "contactPhone": "0282345678",
            "contactEmail": "thotnot.mill@example.vn",
            "location": {"type": "Point", "coordinates": [105.79, 10.03]},
            "operatingRegions": ["VN-CT-thotnot", "VN-CT-codo"],
            "preferredVarieties": ["IR50404", "OM18"],
            "capacityTonsPerMonth": 40,
            "matchingPreferences": {
                "price": 0.7,
                "speed": 0.8,
                "distance": 0.6,
                "relationship": 0.5,
                "cost": 0.7,
            },
            "consentDefaults": {
                "willingToShareContact": True,
                "responseWindowHours": 12,
            },
            "createdAt": _NOW,
            "lastUpdated": _NOW,
        },
    ]
