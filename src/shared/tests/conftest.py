"""Shared fixtures for avis_shared unit tests."""

from __future__ import annotations

import pytest

from avis_shared.models.farmer_profile import PersonalVerification


@pytest.fixture()
def minh_verification() -> PersonalVerification:
    """Seed farmer Nguyễn Văn Minh's personal verification data."""
    return PersonalVerification(
        birthday="1985",
        village="Đông Thắng",
        nationalId="362185004321",
        phoneNumber="0901234567",
    )


@pytest.fixture()
def hung_verification() -> PersonalVerification:
    """Seed farmer Lê Văn Hùng — no national ID on file."""
    return PersonalVerification(
        birthday="1990-06-15",
        village="Trung An",
        nationalId=None,
        phoneNumber="0903456789",
    )
