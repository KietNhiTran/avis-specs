"""Unit tests for Vietnamese numeral normalization."""

from __future__ import annotations

from avis_shared.verification.normalization import (
    normalize_vietnamese_number,
    strip_id_format,
    strip_phone_format,
)


class TestNormalizeVietnameseNumber:
    """Tests for normalize_vietnamese_number."""

    def test_pure_digits_passthrough(self):
        assert normalize_vietnamese_number("1985") == "1985"

    def test_digits_with_spaces(self):
        assert normalize_vietnamese_number("362 185 004 321") == "362185004321"

    def test_digits_with_dashes(self):
        assert normalize_vietnamese_number("0901-234-567") == "0901234567"

    def test_vietnamese_words_year(self):
        assert normalize_vietnamese_number("một chín tám năm") == "1985"

    def test_vietnamese_words_phone(self):
        result = normalize_vietnamese_number(
            "không chín không một hai ba bốn năm sáu bảy"
        )
        assert result == "0901234567"

    def test_alternate_forms_mot(self):
        # mốt = 1 (alternate)
        assert normalize_vietnamese_number("hai mốt") == "21"

    def test_alternate_forms_lam(self):
        # lăm = 5 (alternate after mươi)
        assert normalize_vietnamese_number("hai lăm") == "25"

    def test_without_diacritics(self):
        assert normalize_vietnamese_number("mot chin tam nam") == "1985"

    def test_mixed_digits_and_words(self):
        # If starts with digits, extracts digits
        assert normalize_vietnamese_number("19 tám năm") == "1985"

    def test_empty_string(self):
        assert normalize_vietnamese_number("") == ""

    def test_date_with_dashes(self):
        assert normalize_vietnamese_number("1990-06-15") == "19900615"


class TestStripPhoneFormat:
    """Tests for strip_phone_format."""

    def test_local_number_unchanged(self):
        assert strip_phone_format("0901234567") == "0901234567"

    def test_plus84_prefix(self):
        assert strip_phone_format("+84901234567") == "0901234567"

    def test_84_prefix_without_plus(self):
        # Bare '84' is ambiguous — not stripped (only +84 is recognized)
        assert strip_phone_format("84901234567") == "84901234567"

    def test_spaces_stripped(self):
        assert strip_phone_format("090 123 4567") == "0901234567"

    def test_dashes_stripped(self):
        assert strip_phone_format("090-123-4567") == "0901234567"


class TestStripIdFormat:
    """Tests for strip_id_format."""

    def test_plain_id(self):
        assert strip_id_format("362185004321") == "362185004321"

    def test_id_with_spaces(self):
        assert strip_id_format("362 185 004 321") == "362185004321"

    def test_id_with_dots(self):
        assert strip_id_format("362.185.004.321") == "362185004321"
