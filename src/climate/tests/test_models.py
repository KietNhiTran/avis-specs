"""Unit tests for Pydantic models."""
from __future__ import annotations

import pytest

from climate_agent.models import (
    AlertRecord,
    AgentRegistryEntry,
    AssessRequest,
    AssessmentMetadata,
    HazardType,
    RiskAssessmentResponse,
    ScanRequest,
    Severity,
    SEVERITY_LABELS,
    WeatherObservation,
)


class TestSeverityEnum:
    def test_values(self):
        assert Severity.LOW == 1
        assert Severity.CRITICAL == 4

    def test_labels_match_enum(self):
        for sev in Severity:
            assert sev in SEVERITY_LABELS


class TestAssessRequest:
    def test_alias_population(self):
        req = AssessRequest(farmerId="f-001", regionId="VN-CT-codo")
        assert req.farmer_id == "f-001"
        assert req.region_id == "VN-CT-codo"

    def test_python_name_population(self):
        req = AssessRequest(farmer_id="f-001", region_id="VN-CT-codo")
        assert req.farmer_id == "f-001"


class TestScanRequest:
    def test_optional_region_ids(self):
        req = ScanRequest()
        assert req.region_ids is None

    def test_with_region_ids(self):
        req = ScanRequest(regionIds=["VN-CT-codo", "VN-AG-longxuyen"])
        assert len(req.region_ids) == 2


class TestWeatherObservation:
    def test_parses_cosmos_doc(self):
        doc = {
            "id": "w-001",
            "regionId": "VN-CT-codo",
            "date": "2026-01-01",
            "timestamp": "2026-01-01T00:00:00Z",
            "temperatureCelsius": 32.5,
            "rainfallMm": 5.0,
            "humidityPercent": 80.0,
            "windSpeedKmh": 12.0,
            "weatherScenario": "normal",
            "alertSeverity": 0,
            "source": "seed",
        }
        obs = WeatherObservation(**doc)
        assert obs.temperature_celsius == 32.5
        assert obs.region_id == "VN-CT-codo"


class TestAlertRecord:
    def test_to_cosmos_dict_uses_camel_case(self):
        alert = AlertRecord(
            regionId="VN-CT-codo",
            farmerId="f-001",
            severity=3,
            severityLabel="High",
            hazardType="flood",
            title="Flood Alert",
            description="Heavy rainfall",
            remediation="Move crops",
        )
        doc = alert.to_cosmos_dict()
        assert "regionId" in doc
        assert "farmerId" in doc
        assert "severityLabel" in doc
        assert doc["alertType"] == "climate"

    def test_auto_generated_id(self):
        alert = AlertRecord(
            regionId="VN-CT-codo",
            farmerId="f-001",
            severity=1,
            severityLabel="Low",
            hazardType="drought",
            title="T",
            description="D",
            remediation="R",
        )
        assert alert.id.startswith("alert-")


class TestAgentRegistryEntry:
    def test_to_cosmos_dict(self):
        entry = AgentRegistryEntry(
            id="agent-climate-risk",
            agentId="agent-climate-risk",
            name="Climate Risk Agent",
            description="test",
            version="0.1.0",
            capabilities=["climate-risk-assessment", "alert-generation"],
            endpoint="https://zd-ca-climate-dev-sea.internal",
            inputSchema={
                "type": "object",
                "properties": {
                    "regionId": {"type": "string"},
                    "farmerId": {"type": "string"},
                },
                "required": ["regionId"],
            },
        )
        doc = entry.to_cosmos_dict()
        assert doc["agentId"] == "agent-climate-risk"
        assert doc["protocol"] == "a2a-wrapper"
        assert doc["capabilities"] == ["climate-risk-assessment", "alert-generation"]
        assert doc["endpoint"] == "https://zd-ca-climate-dev-sea.internal"
        assert doc["inputSchema"]["required"] == ["regionId"]
        assert "intents" not in doc
