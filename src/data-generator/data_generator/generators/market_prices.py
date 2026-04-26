"""Generate simulated daily market price records for rice varieties.

Produces 60+ days of prices per variety per region with realistic
fluctuations and occasional price spikes.
"""

from __future__ import annotations

import hashlib
import random
from datetime import datetime, timedelta, timezone

from data_generator.reference_data.regions import SEED_REGIONS
from data_generator.reference_data.varieties import SEED_VARIETIES, RiceVariety

CONTAINER_NAME = "market-prices"
HISTORY_DAYS = 60

# Only the 3 primary trading varieties for market price data
_PRICE_VARIETIES = [v for v in SEED_VARIETIES if v.code in ("IR50404", "Jasmine85", "ST25")]


def _deterministic_seed(region_id: str, variety_code: str, date_str: str) -> int:
    h = hashlib.md5(f"{region_id}:{variety_code}:{date_str}".encode()).hexdigest()
    return int(h[:8], 16)


def _generate_price_series(
    variety: RiceVariety,
    region_id: str,
    start_date: datetime,
    days: int,
) -> list[dict]:
    """Generate a price time series with random walk and occasional spikes."""
    mid_price = (variety.price_min_vnd + variety.price_max_vnd) / 2
    price_range = variety.price_max_vnd - variety.price_min_vnd
    records: list[dict] = []
    current_price = mid_price

    for day_offset in range(days):
        date = start_date + timedelta(days=day_offset)
        date_str = date.strftime("%Y-%m-%d")
        rng = random.Random(_deterministic_seed(region_id, variety.code, date_str))

        # Random walk: ±1-3% daily change
        daily_change_pct = rng.uniform(-0.03, 0.03)
        # Occasional spike: 5-15% jump (5% chance)
        if rng.random() < 0.05:
            daily_change_pct = rng.choice([-1, 1]) * rng.uniform(0.05, 0.15)

        current_price *= (1 + daily_change_pct)
        # Clamp to realistic range (allow ±10% beyond base range for spikes)
        floor = variety.price_min_vnd * 0.9
        ceiling = variety.price_max_vnd * 1.1
        current_price = max(floor, min(ceiling, current_price))

        records.append({
            "id": f"mp-{region_id}-{variety.code}-{date_str}",
            "regionId": region_id,
            "varietyCode": variety.code,
            "varietyName": variety.name,
            "date": date_str,
            "timestamp": date.isoformat(),
            "pricePerKgVnd": round(current_price, 0),
            "currency": "VND",
            "unit": "kg",
            "source": "avis-data-generator",
        })

    return records


def generate() -> list[dict]:
    """Generate 60 days of market prices for 3 varieties across all regions."""
    today = datetime.now(timezone.utc).replace(hour=6, minute=0, second=0, microsecond=0)
    start_date = today - timedelta(days=HISTORY_DAYS)
    records: list[dict] = []

    for region in SEED_REGIONS:
        for variety in _PRICE_VARIETIES:
            records.extend(
                _generate_price_series(variety, region.region_id, start_date, HISTORY_DAYS)
            )

    return records
