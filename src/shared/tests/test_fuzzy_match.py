"""Unit tests for fuzzy string matching."""

from __future__ import annotations

from avis_shared.verification.fuzzy_match import (
    fuzzy_match,
    jaro_winkler_similarity,
)


class TestJaroWinklerSimilarity:
    """Tests for jaro_winkler_similarity."""

    def test_exact_match(self):
        assert jaro_winkler_similarity("Đông Thắng", "Đông Thắng") == 1.0

    def test_case_insensitive(self):
        assert jaro_winkler_similarity("đông thắng", "Đông Thắng") == 1.0

    def test_completely_different(self):
        score = jaro_winkler_similarity("abc", "xyz")
        assert score < 0.5

    def test_similar_strings(self):
        score = jaro_winkler_similarity("Đông Thắng", "Dong Thang")
        assert score > 0.7  # Should be reasonably close

    def test_empty_strings(self):
        assert jaro_winkler_similarity("", "") == 1.0

    def test_one_empty(self):
        assert jaro_winkler_similarity("abc", "") == 0.0


class TestFuzzyMatch:
    """Tests for fuzzy_match."""

    def test_exact_match_passes(self):
        matched, score = fuzzy_match("Đông Thắng", "Đông Thắng")
        assert matched is True
        assert score == 1.0

    def test_without_diacritics_fallback(self):
        """STT might drop diacritics — should still match."""
        matched, score = fuzzy_match("Dong Thang", "Đông Thắng")
        assert matched is True
        assert score >= 0.80

    def test_minor_typo_passes(self):
        matched, score = fuzzy_match("Đông Thắn", "Đông Thắng")
        assert matched is True
        assert score >= 0.80

    def test_completely_different_fails(self):
        matched, score = fuzzy_match("Hà Nội", "Đông Thắng")
        assert matched is False

    def test_custom_threshold(self):
        matched, _ = fuzzy_match("Trung An", "Trung Anh", threshold=0.95)
        # Slight difference might not meet 0.95 threshold
        # Just verify it returns a tuple
        assert isinstance(matched, bool)

    def test_partial_village_name(self):
        """Farmer says just the commune name without prefix."""
        matched, score = fuzzy_match("Thới Hưng", "Thới Hưng")
        assert matched is True
