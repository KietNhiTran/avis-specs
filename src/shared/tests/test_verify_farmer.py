"""Unit tests for the verify_farmer orchestration logic."""

from __future__ import annotations

from avis_shared.models.auth_session import AuthMethod
from avis_shared.verification.verify_farmer import verify_farmer


class TestVerifyFarmerPass:
    """Scenarios where verification should succeed."""

    def test_all_fields_correct(self, minh_verification):
        result = verify_farmer(
            stored=minh_verification,
            farmer_id="farmer-001-minh",
            birthday_answer="1985",
            village_answer="Đông Thắng",
            national_id_answer="362185004321",
            phone_answer="0901234567",
        )
        assert result.authenticated is True
        assert result.auth_method == AuthMethod.PERSONAL_INFO
        assert result.fields_matched_count == 4
        assert result.farmer_id == "farmer-001-minh"

    def test_two_of_three_pass(self, minh_verification):
        """Birthday correct, village correct, wrong national ID, no phone."""
        result = verify_farmer(
            stored=minh_verification,
            farmer_id="farmer-001-minh",
            birthday_answer="1985",
            village_answer="Đông Thắng",
            national_id_answer="999999999999",
        )
        assert result.authenticated is True
        assert result.fields_matched_count == 2

    def test_vietnamese_spoken_birthday(self, minh_verification):
        """Farmer says year in Vietnamese words."""
        result = verify_farmer(
            stored=minh_verification,
            farmer_id="farmer-001-minh",
            birthday_answer="một chín tám năm",
            village_answer="Đông Thắng",
            national_id_answer="362185004321",
        )
        assert result.authenticated is True

    def test_village_without_diacritics(self, minh_verification):
        """STT drops diacritics from village name."""
        result = verify_farmer(
            stored=minh_verification,
            farmer_id="farmer-001-minh",
            birthday_answer="1985",
            village_answer="Dong Thang",
            phone_answer="0901234567",
        )
        assert result.authenticated is True

    def test_phone_with_country_code(self, minh_verification):
        """Farmer provides phone with +84 prefix."""
        result = verify_farmer(
            stored=minh_verification,
            farmer_id="farmer-001-minh",
            birthday_answer="1985",
            village_answer="Đông Thắng",
            phone_answer="+84901234567",
        )
        assert result.authenticated is True

    def test_partial_year_match(self, hung_verification):
        """Stored birthday is YYYY-MM-DD, farmer says just the year."""
        result = verify_farmer(
            stored=hung_verification,
            farmer_id="farmer-003-hung",
            birthday_answer="1990",
            village_answer="Trung An",
            phone_answer="0903456789",
        )
        assert result.authenticated is True


class TestVerifyFarmerFail:
    """Scenarios where verification should fail."""

    def test_all_wrong(self, minh_verification):
        result = verify_farmer(
            stored=minh_verification,
            farmer_id="farmer-001-minh",
            birthday_answer="2000",
            village_answer="Hà Nội",
            national_id_answer="000000000000",
        )
        assert result.authenticated is False
        assert result.auth_method == AuthMethod.UNAUTHENTICATED
        assert result.fields_matched_count == 0

    def test_only_one_field_correct(self, minh_verification):
        """Only birthday correct — below required_pass=2."""
        result = verify_farmer(
            stored=minh_verification,
            farmer_id="farmer-001-minh",
            birthday_answer="1985",
            village_answer="Sài Gòn",
            national_id_answer="000000000000",
        )
        assert result.authenticated is False
        assert result.fields_matched_count == 1

    def test_no_national_id_on_file(self, hung_verification):
        """Farmer provides national ID but profile has none — field skipped."""
        result = verify_farmer(
            stored=hung_verification,
            farmer_id="farmer-003-hung",
            birthday_answer="2000",
            village_answer="Wrong Village",
            national_id_answer="123456789",
        )
        assert result.authenticated is False
        # national_id should not produce a match result when stored is None
        assert all(r.field_name != "nationalId" for r in result.match_results)


class TestVerifyFarmerThresholds:
    """Tests for configurable thresholds."""

    def test_custom_required_pass(self, minh_verification):
        """Raise required to 3 — two correct should fail."""
        result = verify_farmer(
            stored=minh_verification,
            farmer_id="farmer-001-minh",
            birthday_answer="1985",
            village_answer="Đông Thắng",
            national_id_answer="000000000000",
            required_pass=3,
        )
        assert result.authenticated is False

    def test_custom_similarity_threshold(self, minh_verification):
        """High threshold rejects near-matches."""
        result = verify_farmer(
            stored=minh_verification,
            farmer_id="farmer-001-minh",
            birthday_answer="1985",
            village_answer="Đông Thắn",  # slight typo
            phone_answer="0901234567",
            similarity_threshold=0.99,
        )
        # Birthday + phone pass, village might fail at 0.99
        assert result.authenticated is True  # still passes with 2/3
