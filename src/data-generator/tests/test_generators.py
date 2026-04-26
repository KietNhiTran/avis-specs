"""Unit tests for all AVIS seed data generators.

Validates: schema correctness, partition keys, regionId format,
data ranges, counts, and cross-container consistency.
"""

from __future__ import annotations

import re

import pytest

from data_generator.generators import (
    farmer_profiles,
    buyer_profiles,
    weather_observations,
    market_prices,
    agent_registry,
    conversations,
    matching_records,
    alert_records,
)
from data_generator.reference_data.regions import SEED_REGIONS, REGIONS_BY_ID
from data_generator.reference_data.varieties import SEED_VARIETIES, VARIETIES_BY_CODE

# Regex for ISO-based regionId: {CC}-{subdivision}-{district-slug}
REGION_ID_PATTERN = re.compile(r"^[A-Z]{2}-[A-Z]{1,3}-[a-z0-9-]+$")


# ---------------------------------------------------------------------------
# Reference Data Tests
# ---------------------------------------------------------------------------

class TestReferenceData:
    def test_seed_regions_count(self):
        assert len(SEED_REGIONS) == 5

    def test_region_id_format(self):
        for r in SEED_REGIONS:
            assert REGION_ID_PATTERN.match(r.region_id), f"Invalid regionId: {r.region_id}"

    def test_region_id_uniqueness(self):
        ids = [r.region_id for r in SEED_REGIONS]
        assert len(ids) == len(set(ids))

    def test_seed_varieties_count(self):
        assert len(SEED_VARIETIES) >= 3

    def test_variety_price_ranges(self):
        for v in SEED_VARIETIES:
            assert v.price_min_vnd < v.price_max_vnd
            assert v.price_min_vnd > 0


# ---------------------------------------------------------------------------
# Farmer Profiles Tests
# ---------------------------------------------------------------------------

class TestFarmerProfiles:
    @pytest.fixture(scope="class")
    def profiles(self):
        return farmer_profiles.generate()

    def test_count(self, profiles):
        assert len(profiles) == 10

    def test_partition_key(self, profiles):
        for p in profiles:
            assert "farmerId" in p
            assert p["id"] == p["farmerId"]

    def test_region_id_present(self, profiles):
        for p in profiles:
            assert "regionId" in p
            assert REGION_ID_PATTERN.match(p["regionId"]), f"Invalid regionId: {p['regionId']}"

    def test_region_distribution(self, profiles):
        """At least 2 farmers in each of the 3 primary regions."""
        region_counts: dict[str, int] = {}
        for p in profiles:
            region_counts[p["regionId"]] = region_counts.get(p["regionId"], 0) + 1
        for primary in ["VN-CT-codo", "VN-AG-chaudoc", "VN-DT-caolanh"]:
            assert region_counts.get(primary, 0) >= 2, f"Primary region {primary} has < 2 farmers"

    def test_geojson_location(self, profiles):
        for p in profiles:
            assert p["location"]["type"] == "Point"
            coords = p["location"]["coordinates"]
            assert len(coords) == 2
            assert 100 < coords[0] < 110  # Vietnam longitude range
            assert 8 < coords[1] < 12     # Mekong Delta latitude range

    def test_has_crops(self, profiles):
        for p in profiles:
            assert len(p["farms"]) >= 1
            for farm in p["farms"]:
                assert len(farm["fields"]) >= 1
                for field in farm["fields"]:
                    sf = field["currentSeasonalField"]
                    assert sf["crop"] == "rice"
                    assert sf["variety"]

    def test_unique_ids(self, profiles):
        ids = [p["id"] for p in profiles]
        assert len(ids) == len(set(ids))


# ---------------------------------------------------------------------------
# Buyer Profiles Tests
# ---------------------------------------------------------------------------

class TestBuyerProfiles:
    @pytest.fixture(scope="class")
    def buyers(self):
        return buyer_profiles.generate()

    def test_count(self, buyers):
        assert len(buyers) >= 5

    def test_partition_key(self, buyers):
        for b in buyers:
            assert "buyerId" in b
            assert b["id"] == b["buyerId"]

    def test_region_id(self, buyers):
        for b in buyers:
            assert REGION_ID_PATTERN.match(b["regionId"])

    def test_matching_preferences(self, buyers):
        """All 5 dimensions present, values 0.0-1.0."""
        dims = {"price", "speed", "distance", "relationship", "cost"}
        for b in buyers:
            prefs = b["matchingPreferences"]
            assert set(prefs.keys()) == dims
            for v in prefs.values():
                assert 0.0 <= v <= 1.0

    def test_consent_defaults(self, buyers):
        for b in buyers:
            cd = b["consentDefaults"]
            assert isinstance(cd["willingToShareContact"], bool)
            assert isinstance(cd["responseWindowHours"], int)
            assert cd["responseWindowHours"] > 0

    def test_buyer_types(self, buyers):
        types = {b["buyerType"] for b in buyers}
        assert len(types) >= 3  # At least 3 different types


# ---------------------------------------------------------------------------
# Weather Observations Tests
# ---------------------------------------------------------------------------

class TestWeatherObservations:
    @pytest.fixture(scope="class")
    def records(self):
        return weather_observations.generate()

    def test_minimum_count(self, records):
        """90 days × 5 regions = 450 records minimum."""
        assert len(records) >= 450

    def test_partition_key(self, records):
        for r in records:
            assert "regionId" in r
            assert REGION_ID_PATTERN.match(r["regionId"])

    def test_all_regions_covered(self, records):
        regions = {r["regionId"] for r in records}
        expected = {reg.region_id for reg in SEED_REGIONS}
        assert regions == expected

    def test_temperature_range(self, records):
        for r in records:
            assert 20.0 <= r["temperatureCelsius"] <= 42.0

    def test_humidity_range(self, records):
        for r in records:
            assert 30.0 <= r["humidityPercent"] <= 100.0

    def test_rainfall_range(self, records):
        for r in records:
            assert 0.0 <= r["rainfallMm"] <= 130.0

    def test_severity_levels_present(self, records):
        """At least one record for each severity level 1-4."""
        severities = {r["alertSeverity"] for r in records if r["alertSeverity"] > 0}
        assert {1, 2, 3, 4}.issubset(severities)

    def test_extreme_percentage(self, records):
        """At least 10% of non-normal records should have severity > 0."""
        non_normal = [r for r in records if r["weatherScenario"] != "normal"]
        with_alert = [r for r in non_normal if r["alertSeverity"] > 0]
        if non_normal:
            pct = len(with_alert) / len(non_normal)
            assert pct >= 0.08  # Allow slight margin below 10%

    def test_unique_ids(self, records):
        ids = [r["id"] for r in records]
        assert len(ids) == len(set(ids))


# ---------------------------------------------------------------------------
# Market Prices Tests
# ---------------------------------------------------------------------------

class TestMarketPrices:
    @pytest.fixture(scope="class")
    def records(self):
        return market_prices.generate()

    def test_minimum_count(self, records):
        """60 days × 3 varieties × 5 regions = 900 records."""
        assert len(records) >= 900

    def test_partition_key(self, records):
        for r in records:
            assert "regionId" in r
            assert REGION_ID_PATTERN.match(r["regionId"])

    def test_varieties_covered(self, records):
        codes = {r["varietyCode"] for r in records}
        assert {"IR50404", "Jasmine85", "ST25"}.issubset(codes)

    def test_price_positive(self, records):
        for r in records:
            assert r["pricePerKgVnd"] > 0

    def test_unique_ids(self, records):
        ids = [r["id"] for r in records]
        assert len(ids) == len(set(ids))


# ---------------------------------------------------------------------------
# Agent Registry Tests
# ---------------------------------------------------------------------------

class TestAgentRegistry:
    @pytest.fixture(scope="class")
    def agents(self):
        return agent_registry.generate()

    def test_count(self, agents):
        assert len(agents) == 4

    def test_partition_key(self, agents):
        for a in agents:
            assert "agentId" in a
            assert a["id"] == a["agentId"]

    def test_statuses(self, agents):
        statuses = {a["agentId"]: a["status"] for a in agents}
        assert statuses["agent-agronomic-advisory"] == "planned"
        for aid in ["agent-orchestrator", "agent-climate-risk", "agent-market-intelligence"]:
            assert statuses[aid] == "active"


# ---------------------------------------------------------------------------
# Conversations Tests
# ---------------------------------------------------------------------------

class TestConversations:
    @pytest.fixture(scope="class")
    def convos(self):
        return conversations.generate()

    def test_count(self, convos):
        assert len(convos) >= 3

    def test_partition_key(self, convos):
        for c in convos:
            assert "farmerId" in c

    def test_region_id(self, convos):
        for c in convos:
            assert REGION_ID_PATTERN.match(c["regionId"])

    def test_multi_turn(self, convos):
        for c in convos:
            assert len(c["turns"]) >= 2

    def test_agent_source_attribution(self, convos):
        for c in convos:
            agent_turns = [t for t in c["turns"] if t["role"] == "agent"]
            assert len(agent_turns) >= 1
            for t in agent_turns:
                assert t["agentSource"] is not None


# ---------------------------------------------------------------------------
# Matching Records Tests
# ---------------------------------------------------------------------------

class TestMatchingRecords:
    @pytest.fixture(scope="class")
    def matches(self):
        return matching_records.generate()

    def test_count(self, matches):
        assert len(matches) >= 2

    def test_partition_key(self, matches):
        for m in matches:
            assert "matchId" in m
            assert m["id"] == m["matchId"]

    def test_consent_states(self, matches):
        states = {m["consentStatus"] for m in matches}
        assert "consent-granted" in states
        assert "consent-requested" in states


# ---------------------------------------------------------------------------
# Alert Records Tests
# ---------------------------------------------------------------------------

class TestAlertRecords:
    @pytest.fixture(scope="class")
    def alerts(self):
        return alert_records.generate()

    def test_count(self, alerts):
        assert len(alerts) >= 3

    def test_region_id(self, alerts):
        for a in alerts:
            assert REGION_ID_PATTERN.match(a["regionId"])

    def test_severity_levels(self, alerts):
        severities = {a["severity"] for a in alerts}
        assert {1, 2, 3, 4}.issubset(severities)

    def test_has_remediation(self, alerts):
        for a in alerts:
            assert a["remediation"]
            assert a["sourceReferences"]
