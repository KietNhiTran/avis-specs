"""Rice variety reference data for AVIS seed data generation.

Variety names, FAO crop codes, and realistic Mekong Delta price ranges.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RiceVariety:
    """A rice variety with market price metadata."""

    code: str               # Short code used in data, e.g., "IR50404"
    name: str               # Full display name
    fao_crop_code: str      # FAO crop classification
    price_min_vnd: float    # Min price per kg (VND)
    price_max_vnd: float    # Max price per kg (VND)
    growth_days: int        # Typical growth cycle in days


# ---------------------------------------------------------------------------
# Mekong Delta rice varieties (prices in VND/kg, 2025-2026 range)
# ---------------------------------------------------------------------------

SEED_VARIETIES: list[RiceVariety] = [
    RiceVariety(
        code="IR50404",
        name="IR 50404",
        fao_crop_code="0113",   # FAO paddy rice
        price_min_vnd=7_500,
        price_max_vnd=9_000,
        growth_days=95,
    ),
    RiceVariety(
        code="Jasmine85",
        name="Jasmine 85",
        fao_crop_code="0113",
        price_min_vnd=9_000,
        price_max_vnd=12_000,
        growth_days=105,
    ),
    RiceVariety(
        code="ST25",
        name="ST25",
        fao_crop_code="0113",
        price_min_vnd=12_000,
        price_max_vnd=16_000,
        growth_days=110,
    ),
    RiceVariety(
        code="OM18",
        name="OM 18",
        fao_crop_code="0113",
        price_min_vnd=8_500,
        price_max_vnd=11_000,
        growth_days=100,
    ),
    RiceVariety(
        code="Nang Hoa 9",
        name="Nàng Hoa 9",
        fao_crop_code="0113",
        price_min_vnd=10_000,
        price_max_vnd=13_500,
        growth_days=105,
    ),
]

VARIETIES_BY_CODE: dict[str, RiceVariety] = {v.code: v for v in SEED_VARIETIES}
