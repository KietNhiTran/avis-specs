"""Unit tests for the weighted scoring algorithm."""
from __future__ import annotations

import pytest

from avis_shared.models.matching_record import CriteriaWeights
from market_agent.services.scoring_engine import (
    normalise_weights,
    rank_buyers,
    score_buyer,
)


class TestNormaliseWeights:
    def test_normalises_to_sum_one(self):
        w = CriteriaWeights(price=1.0, speed=1.0, distance=1.0, relationship=1.0, cost=1.0)
        n = normalise_weights(w)
        total = n.price + n.speed + n.distance + n.relationship + n.cost
        assert abs(total - 1.0) < 1e-9

    def test_single_nonzero(self):
        w = CriteriaWeights(price=0.8, speed=0.0, distance=0.0, relationship=0.0, cost=0.0)
        n = normalise_weights(w)
        assert n.price == 1.0
        assert n.speed == 0.0

    def test_zero_weights_returns_zero_vector(self, zero_weights):
        n = normalise_weights(zero_weights)
        assert n.price == 0.0
        assert n.speed == 0.0
        assert n.distance == 0.0
        assert n.relationship == 0.0
        assert n.cost == 0.0


class TestScoreBuyer:
    def test_score_within_range(self, sample_buyer_mill, equal_weights):
        result = score_buyer(sample_buyer_mill, normalise_weights(equal_weights))
        assert 0.0 <= result.composite_score <= 1.0

    def test_all_dimensions_populated(self, sample_buyer_mill, equal_weights):
        result = score_buyer(sample_buyer_mill, normalise_weights(equal_weights))
        for attr in ("price", "speed", "distance", "relationship", "cost"):
            assert 0.0 <= getattr(result.dimensions, attr) <= 1.0


class TestRankBuyers:
    def test_returns_descending_order(
        self, sample_buyer_mill, sample_buyer_exporter, sample_buyer_wholesaler, equal_weights
    ):
        buyers = [sample_buyer_mill, sample_buyer_exporter, sample_buyer_wholesaler]
        ranked = rank_buyers(buyers, equal_weights)
        assert len(ranked) == 3
        scores = [r.composite_score for r in ranked]
        assert scores == sorted(scores, reverse=True)

    def test_price_only_ranks_highest_price_first(
        self, sample_buyer_mill, sample_buyer_exporter, sample_buyer_wholesaler, price_only_weights
    ):
        """AC #5: all weight on price → highest-price buyer first."""
        buyers = [sample_buyer_mill, sample_buyer_exporter, sample_buyer_wholesaler]
        ranked = rank_buyers(buyers, price_only_weights)
        # Wholesaler has price=0.9, mill has price=0.8, exporter has price=0.6
        assert ranked[0].buyer_id == "buyer-004-caolanh-wholesaler"
        assert ranked[-1].buyer_id == "buyer-002-mekong-export"

    def test_distance_only_ranks_nearest_first(
        self, sample_buyer_mill, sample_buyer_exporter, distance_only_weights
    ):
        """AC #5: all weight on distance → nearest buyer first (with farmer coords)."""
        # Farmer at [105.7, 9.9] — mill at [105.72, 9.92] is closer than exporter at [105.14, 10.72]
        farmer_coords = (105.7, 9.9)
        buyers = [sample_buyer_exporter, sample_buyer_mill]
        ranked = rank_buyers(buyers, distance_only_weights, farmer_coords=farmer_coords)
        assert ranked[0].buyer_id == "buyer-001-thanhlong-mill"

    def test_empty_buyers_returns_empty(self, equal_weights):
        ranked = rank_buyers([], equal_weights)
        assert ranked == []

    def test_zero_weights_no_crash(
        self, sample_buyer_mill, zero_weights
    ):
        """Zero weights should still return results (all scores = 0)."""
        ranked = rank_buyers([sample_buyer_mill], zero_weights)
        assert len(ranked) == 1
        assert ranked[0].composite_score == 0.0

    def test_missing_buyer_preferences(self, equal_weights):
        """Buyer with no matchingPreferences should use defaults."""
        buyer = {
            "id": "buyer-no-prefs",
            "buyerId": "buyer-no-prefs",
            "buyerType": "mill",
        }
        ranked = rank_buyers([buyer], equal_weights)
        assert len(ranked) == 1
        assert ranked[0].composite_score >= 0.0
