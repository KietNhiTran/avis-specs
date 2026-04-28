"""Generate 10 farmer profiles distributed across seed regions.

Absorbs and extends the existing src/shared/avis_shared/seed_farmer_profiles.py
data, adding regionId and distributing across 5 regions per the issue spec:
  - VN-CT-codo: 3 farmers (existing Minh, Lan + 1 new)
  - VN-AG-chaudoc: 2 farmers
  - VN-DT-caolanh: 2 farmers
  - VN-CT-thotnot: 2 farmers (existing Hùng + 1 new)
  - VN-BT-binhdai: 1 farmer
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

CONTAINER_NAME = "farmer-profiles"

_NOW = datetime.now(timezone.utc)
_NOW_ISO = _NOW.isoformat()


def _farmer(
    num: int,
    slug: str,
    name: str,
    region_id: str,
    village: str,
    district: str,
    province: str,
    lon: float,
    lat: float,
    phone: str,
    birthday: str,
    national_id: str | None,
    cooperative: str,
    fields: list[dict],
    consent_market: bool = True,
    consent_sharing: bool = True,
) -> dict:
    farmer_id = f"farmer-{num:03d}-{slug}"
    total_ha = sum(f["currentSeasonalField"]["areaHectares"] for f in fields)
    return {
        "id": farmer_id,
        "farmerId": farmer_id,
        "regionId": region_id,
        "name": name,
        "personalVerification": {
            "birthday": birthday,
            "village": village,
            "nationalId": national_id,
            "phoneNumber": phone,
        },
        "location": {"type": "Point", "coordinates": [lon, lat]},
        "phone": phone,
        "language": "vi-VN",
        "cooperativeName": cooperative,
        "farms": [
            {
                "farmId": f"farm-{slug}-01",
                "locationDescription": f"{village} commune, {district} district, {province} province",
                "totalAreaHectares": round(total_ha, 1),
                "fields": fields,
            }
        ],
        "consentSettings": {
            "allowMarketRecommendations": consent_market,
            "allowDataSharingWithBuyers": consent_sharing,
            "consentGivenDate": "2026-01-15T05:30:00Z",
        },
        "createdAt": _NOW_ISO,
        "lastUpdated": _NOW_ISO,
    }


def _field(
    slug: str,
    idx: int,
    lon: float,
    lat: float,
    variety: str,
    season: str,
    year: int,
    planting: str | None,
    harvest: str | None,
    ha: float,
    phase: str,
) -> dict:
    season_abbr = {"winter-spring": "ws", "summer-autumn": "sa", "autumn-winter": "aw"}
    sf_id = f"sf-{slug}-{idx:02d}-{year}-{season_abbr.get(season, season[:2])}"
    return {
        "fieldId": f"field-{slug}-{idx:02d}",
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
        "currentSeasonalField": {
            "seasonalFieldId": sf_id,
            "season": season,
            "year": year,
            "crop": "rice",
            "variety": variety,
            "plantingDate": planting,
            "expectedHarvestDate": harvest,
            "areaHectares": ha,
            "statusPhase": phase,
        },
    }


def generate() -> list[dict]:
    """Return 10 farmer profile documents."""
    return [
        # ── VN-CT-codo (3 farmers) ── Cờ Đỏ, Cần Thơ ──
        _farmer(
            1, "minh", "Nguyễn Văn Minh", "VN-CT-codo",
            "Đông Thắng", "Cờ Đỏ", "Cần Thơ",
            105.70, 9.90, "0901234567", "1985", "362185004321",
            "Đông Thắng Agricultural Cooperative",
            [
                _field("minh", 1, 105.698, 9.902, "IR 50404", "winter-spring", 2026,
                       (_NOW - timedelta(days=120)).strftime("%Y-%m-%dT00:00:00Z"),
                       (_NOW + timedelta(days=10)).strftime("%Y-%m-%dT00:00:00Z"),
                       0.6, "dough"),
                _field("minh", 2, 105.701, 9.899, "OM 18", "summer-autumn", 2026,
                       "2026-04-01T00:00:00Z", "2026-07-15T00:00:00Z", 0.6, "seedling"),
                _field("minh", 3, 105.703, 9.897, "IR 50404", "autumn-winter", 2026,
                       None, None, 0.6, "not-planted"),
            ],
        ),
        _farmer(
            2, "lan", "Trần Thị Lan", "VN-CT-codo",
            "Thới Hưng", "Cờ Đỏ", "Cần Thơ",
            105.65, 9.85, "0917654321", "1978", "362178009876",
            "Thới Hưng Agricultural Cooperative",
            [
                _field("lan", 1, 105.648, 9.852, "Jasmine 85", "winter-spring", 2026,
                       "2025-12-20T00:00:00Z", "2026-04-25T00:00:00Z", 0.6, "flowering"),
                _field("lan", 2, 105.652, 9.849, "OM 18", "summer-autumn", 2026,
                       None, None, 0.6, "not-planted"),
            ],
            consent_sharing=False,
        ),
        _farmer(
            4, "hoa", "Phạm Thị Hoa", "VN-CT-codo",
            "Thới Đông", "Cờ Đỏ", "Cần Thơ",
            105.72, 9.91, "0909876543", "1992", "362192005678",
            "Thới Đông Agricultural Cooperative",
            [
                _field("hoa", 1, 105.718, 9.912, "ST25", "winter-spring", 2026,
                       "2025-12-18T00:00:00Z", "2026-04-22T00:00:00Z", 0.8, "flowering"),
            ],
        ),

        # ── VN-CT-thotnot (2 farmers) ── Thốt Nốt, Cần Thơ ──
        _farmer(
            3, "hung", "Lê Văn Hùng", "VN-CT-thotnot",
            "Trung An", "Thốt Nốt", "Cần Thơ",
            105.78, 10.02, "0938765432", "1990-06-15", None,
            "Trung An Agricultural Cooperative",
            [
                _field("hung", 1, 105.781, 10.021, "IR 50404", "winter-spring", 2026,
                       "2025-12-10T00:00:00Z", "2026-04-15T00:00:00Z", 1.2, "maturity"),
            ],
        ),
        _farmer(
            5, "tuan", "Võ Văn Tuấn", "VN-CT-thotnot",
            "Trung Nhứt", "Thốt Nốt", "Cần Thơ",
            105.76, 10.01, "0976543210", "1988", "362188007654",
            "Trung Nhứt Agricultural Cooperative",
            [
                _field("tuan", 1, 105.762, 10.008, "OM 18", "winter-spring", 2026,
                       "2025-12-12T00:00:00Z", "2026-04-18T00:00:00Z", 1.0, "dough"),
                _field("tuan", 2, 105.758, 10.012, "IR 50404", "summer-autumn", 2026,
                       None, None, 0.5, "not-planted"),
            ],
        ),

        # ── VN-AG-chaudoc (2 farmers) ── Châu Đốc, An Giang ──
        _farmer(
            6, "thanh", "Nguyễn Thị Thanh", "VN-AG-chaudoc",
            "Vĩnh Tế", "Châu Đốc", "An Giang",
            105.13, 10.71, "0965432109", "1975", "891175003456",
            "Vĩnh Tế Agricultural Cooperative",
            [
                _field("thanh", 1, 105.128, 10.712, "Jasmine 85", "winter-spring", 2026,
                       "2025-12-25T00:00:00Z", "2026-04-28T00:00:00Z", 0.9, "tillering"),
                _field("thanh", 2, 105.132, 10.708, "ST25", "summer-autumn", 2026,
                       None, None, 0.5, "not-planted"),
            ],
        ),
        _farmer(
            7, "duc", "Trần Văn Đức", "VN-AG-chaudoc",
            "Châu Phú", "Châu Đốc", "An Giang",
            105.10, 10.68, "0943210987", "1982", "891182006789",
            "Châu Phú Agricultural Cooperative",
            [
                _field("duc", 1, 105.098, 10.682, "IR 50404", "winter-spring", 2026,
                       "2025-12-08T00:00:00Z", "2026-04-12T00:00:00Z", 1.5, "maturity"),
            ],
        ),

        # ── VN-DT-caolanh (2 farmers) ── Cao Lãnh, Đồng Tháp ──
        _farmer(
            8, "mai", "Lê Thị Mai", "VN-DT-caolanh",
            "Mỹ Hiệp", "Cao Lãnh", "Đồng Tháp",
            105.64, 10.47, "0954321098", "1995", "871195008901",
            "Mỹ Hiệp Agricultural Cooperative",
            [
                _field("mai", 1, 105.638, 10.472, "ST25", "winter-spring", 2026,
                       "2025-12-22T00:00:00Z", "2026-04-26T00:00:00Z", 0.7, "flowering"),
            ],
        ),
        _farmer(
            9, "binh", "Phạm Văn Bình", "VN-DT-caolanh",
            "Mỹ Thọ", "Cao Lãnh", "Đồng Tháp",
            105.62, 10.45, "0932109876", "1970", "871170002345",
            "Mỹ Thọ Agricultural Cooperative",
            [
                _field("binh", 1, 105.618, 10.452, "IR 50404", "winter-spring", 2026,
                       "2025-12-05T00:00:00Z", "2026-04-10T00:00:00Z", 2.0, "harvest-ready"),
                _field("binh", 2, 105.622, 10.448, "Jasmine 85", "summer-autumn", 2026,
                       "2026-04-15T00:00:00Z", "2026-07-30T00:00:00Z", 1.0, "seedling"),
            ],
        ),

        # ── VN-BT-binhdai (1 farmer) ── Bình Đại, Bến Tre ──
        _farmer(
            10, "linh", "Đỗ Thị Linh", "VN-BT-binhdai",
            "Bình Thắng", "Bình Đại", "Bến Tre",
            106.61, 10.19, "0921098765", "1987", "832187001234",
            "Bình Thắng Agricultural Cooperative",
            [
                _field("linh", 1, 106.608, 10.192, "OM 18", "winter-spring", 2026,
                       "2025-12-28T00:00:00Z", "2026-04-30T00:00:00Z", 0.5, "tillering"),
                _field("linh", 2, 106.612, 10.188, "Nàng Hoa 9", "summer-autumn", 2026,
                       None, None, 0.4, "not-planted"),
            ],
        ),
    ]
