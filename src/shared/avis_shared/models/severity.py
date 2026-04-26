"""Shared severity classification types used across all AVIS agent services."""
from __future__ import annotations

from enum import IntEnum


class Severity(IntEnum):
    """4-level severity classification for climate and agricultural risks."""

    LOW = 1
    MODERATE = 2
    HIGH = 3
    CRITICAL = 4


SEVERITY_LABELS: dict[int, str] = {
    1: "Low",
    2: "Moderate",
    3: "High",
    4: "Critical",
}
