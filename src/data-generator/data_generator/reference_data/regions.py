"""ISO 3166-2 based region definitions for AVIS seed data.

Each region maps to a Cosmos DB partition key value used across
weather-observations, alert-records, and market-prices containers.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Region:
    """A geographic region used as a Cosmos DB partition key."""

    region_id: str          # e.g., "VN-CT-codo"
    country_code: str       # ISO 3166-1 alpha-2, e.g., "VN"
    province_code: str      # ISO 3166-2 subdivision, e.g., "CT"
    province_name: str      # e.g., "Cần Thơ"
    district_slug: str      # e.g., "codo"
    district_name: str      # e.g., "Cờ Đỏ"
    center_lon: float       # GeoJSON longitude
    center_lat: float       # GeoJSON latitude
    weather_scenario: str   # e.g., "heat-stress", "flood", "drought", "pest-disease", "normal"


# ---------------------------------------------------------------------------
# MVP Seed Regions — Vietnam Mekong Delta
# ---------------------------------------------------------------------------

SEED_REGIONS: list[Region] = [
    Region(
        region_id="VN-CT-codo",
        country_code="VN",
        province_code="CT",
        province_name="Cần Thơ",
        district_slug="codo",
        district_name="Cờ Đỏ",
        center_lon=105.70,
        center_lat=9.90,
        weather_scenario="heat-stress",
    ),
    Region(
        region_id="VN-CT-thotnot",
        country_code="VN",
        province_code="CT",
        province_name="Cần Thơ",
        district_slug="thotnot",
        district_name="Thốt Nốt",
        center_lon=105.78,
        center_lat=10.02,
        weather_scenario="pest-disease",
    ),
    Region(
        region_id="VN-AG-chaudoc",
        country_code="VN",
        province_code="AG",
        province_name="An Giang",
        district_slug="chaudoc",
        district_name="Châu Đốc",
        center_lon=105.12,
        center_lat=10.70,
        weather_scenario="flood",
    ),
    Region(
        region_id="VN-DT-caolanh",
        country_code="VN",
        province_code="DT",
        province_name="Đồng Tháp",
        district_slug="caolanh",
        district_name="Cao Lãnh",
        center_lon=105.63,
        center_lat=10.46,
        weather_scenario="drought",
    ),
    Region(
        region_id="VN-BT-binhdai",
        country_code="VN",
        province_code="BT",
        province_name="Bến Tre",
        district_slug="binhdai",
        district_name="Bình Đại",
        center_lon=106.60,
        center_lat=10.18,
        weather_scenario="normal",
    ),
]

REGIONS_BY_ID: dict[str, Region] = {r.region_id: r for r in SEED_REGIONS}
