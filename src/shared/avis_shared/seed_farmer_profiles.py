"""Seed farmer-profiles into Cosmos DB for dev/demo use.

Usage:
    python -m avis_shared.seed_farmer_profiles

Requires:
    COSMOS_ENDPOINT env var (e.g. https://zd-cosmos-avis-dev-sea.documents.azure.com:443/)
    Azure CLI logged-in identity with 'Cosmos DB Built-in Data Contributor' role
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timezone

from azure.cosmos import CosmosClient
from azure.identity import DefaultAzureCredential

DATABASE_NAME = "avis-db"
CONTAINER_NAME = "farmer-profiles"

SEED_PROFILES = [
    {
        "id": "farmer-001-minh",
        "farmerId": "farmer-001-minh",
        "name": "Nguyễn Văn Minh",
        "personalVerification": {
            "birthday": "1985",
            "village": "Đông Thắng",
            "nationalId": "362185004321",
            "phoneNumber": "0901234567",
        },
        "location": {"type": "Point", "coordinates": [105.7, 9.9]},
        "phone": "0901234567",
        "language": "vi-VN",
        "cooperativeName": "Đông Thắng Agricultural Cooperative",
        "farms": [
            {
                "farmId": "farm-minh-01",
                "locationDescription": "Đông Thắng commune, Cờ Đỏ district, Cần Thơ province",
                "totalAreaHectares": 1.8,
                "fields": [
                    {
                        "fieldId": "field-minh-01",
                        "geometry": {"type": "Point", "coordinates": [105.698, 9.902]},
                        "currentSeasonalField": {
                            "seasonalFieldId": "sf-minh-01-2026-ws",
                            "season": "winter-spring",
                            "year": 2026,
                            "crop": "rice",
                            "variety": "IR 50404",
                            "plantingDate": "2025-12-15T00:00:00Z",
                            "expectedHarvestDate": "2026-04-20T00:00:00Z",
                            "areaHectares": 0.6,
                            "statusPhase": "dough",
                        },
                    },
                    {
                        "fieldId": "field-minh-02",
                        "geometry": {"type": "Point", "coordinates": [105.701, 9.899]},
                        "currentSeasonalField": {
                            "seasonalFieldId": "sf-minh-02-2026-sa",
                            "season": "summer-autumn",
                            "year": 2026,
                            "crop": "rice",
                            "variety": "OM 18",
                            "plantingDate": "2026-04-01T00:00:00Z",
                            "expectedHarvestDate": "2026-07-15T00:00:00Z",
                            "areaHectares": 0.6,
                            "statusPhase": "seedling",
                        },
                    },
                    {
                        "fieldId": "field-minh-03",
                        "geometry": {"type": "Point", "coordinates": [105.703, 9.897]},
                        "currentSeasonalField": {
                            "seasonalFieldId": "sf-minh-03-2026-aw",
                            "season": "autumn-winter",
                            "year": 2026,
                            "crop": "rice",
                            "variety": "IR 50404",
                            "plantingDate": None,
                            "expectedHarvestDate": None,
                            "areaHectares": 0.6,
                            "statusPhase": "not-planted",
                        },
                    },
                ],
            }
        ],
        "consentSettings": {
            "allowMarketRecommendations": True,
            "allowDataSharingWithBuyers": True,
            "consentGivenDate": "2026-01-15T05:30:00Z",
        },
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "lastUpdated": datetime.now(timezone.utc).isoformat(),
    },
    {
        "id": "farmer-002-lan",
        "farmerId": "farmer-002-lan",
        "name": "Trần Thị Lan",
        "personalVerification": {
            "birthday": "1978",
            "village": "Thới Hưng",
            "nationalId": "362178009876",
            "phoneNumber": "0917654321",
        },
        "location": {"type": "Point", "coordinates": [105.65, 9.85]},
        "phone": "0917654321",
        "language": "vi-VN",
        "cooperativeName": "Thới Hưng Agricultural Cooperative",
        "farms": [
            {
                "farmId": "farm-lan-01",
                "locationDescription": "Thới Hưng commune, Cờ Đỏ district, Cần Thơ province",
                "totalAreaHectares": 1.2,
                "fields": [
                    {
                        "fieldId": "field-lan-01",
                        "geometry": {"type": "Point", "coordinates": [105.648, 9.852]},
                        "currentSeasonalField": {
                            "seasonalFieldId": "sf-lan-01-2026-ws",
                            "season": "winter-spring",
                            "year": 2026,
                            "crop": "rice",
                            "variety": "Jasmine 85",
                            "plantingDate": "2025-12-20T00:00:00Z",
                            "expectedHarvestDate": "2026-04-25T00:00:00Z",
                            "areaHectares": 0.6,
                            "statusPhase": "flowering",
                        },
                    },
                    {
                        "fieldId": "field-lan-02",
                        "geometry": {"type": "Point", "coordinates": [105.652, 9.849]},
                        "currentSeasonalField": {
                            "seasonalFieldId": "sf-lan-02-2026-sa",
                            "season": "summer-autumn",
                            "year": 2026,
                            "crop": "rice",
                            "variety": "OM 18",
                            "plantingDate": None,
                            "expectedHarvestDate": None,
                            "areaHectares": 0.6,
                            "statusPhase": "not-planted",
                        },
                    },
                ],
            }
        ],
        "consentSettings": {
            "allowMarketRecommendations": True,
            "allowDataSharingWithBuyers": False,
            "consentGivenDate": "2026-02-01T08:00:00Z",
        },
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "lastUpdated": datetime.now(timezone.utc).isoformat(),
    },
    {
        "id": "farmer-003-hung",
        "farmerId": "farmer-003-hung",
        "name": "Lê Văn Hùng",
        "personalVerification": {
            "birthday": "1990-06-15",
            "village": "Trung An",
            "nationalId": None,
            "phoneNumber": "0938765432",
        },
        "location": {"type": "Point", "coordinates": [105.78, 10.02]},
        "phone": "0938765432",
        "language": "vi-VN",
        "cooperativeName": "Trung An Agricultural Cooperative",
        "farms": [
            {
                "farmId": "farm-hung-01",
                "locationDescription": "Trung An commune, Thốt Nốt district, Cần Thơ province",
                "totalAreaHectares": 2.4,
                "fields": [
                    {
                        "fieldId": "field-hung-01",
                        "geometry": {"type": "Point", "coordinates": [105.781, 10.021]},
                        "currentSeasonalField": {
                            "seasonalFieldId": "sf-hung-01-2026-ws",
                            "season": "winter-spring",
                            "year": 2026,
                            "crop": "rice",
                            "variety": "IR 50404",
                            "plantingDate": "2025-12-10T00:00:00Z",
                            "expectedHarvestDate": "2026-04-15T00:00:00Z",
                            "areaHectares": 1.2,
                            "statusPhase": "maturity",
                        },
                    },
                ],
            }
        ],
        "consentSettings": {
            "allowMarketRecommendations": True,
            "allowDataSharingWithBuyers": True,
            "consentGivenDate": "2026-03-10T06:00:00Z",
        },
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "lastUpdated": datetime.now(timezone.utc).isoformat(),
    },
]


def main() -> None:
    endpoint = os.environ.get("COSMOS_ENDPOINT")
    if not endpoint:
        print("Error: COSMOS_ENDPOINT environment variable is required.")
        print("Example: https://zd-cosmos-avis-dev-sea.documents.azure.com:443/")
        sys.exit(1)

    credential = DefaultAzureCredential()
    client = CosmosClient(url=endpoint, credential=credential)
    database = client.get_database_client(DATABASE_NAME)
    container = database.get_container_client(CONTAINER_NAME)

    for profile in SEED_PROFILES:
        farmer_id = profile["farmerId"]
        try:
            container.upsert_item(profile)
            print(f"  Seeded: {farmer_id} ({profile['name']})")
        except Exception as exc:
            print(f"  Failed: {farmer_id} — {exc}")

    print(f"\nDone. Seeded {len(SEED_PROFILES)} farmer profiles into {CONTAINER_NAME}.")


if __name__ == "__main__":
    main()
