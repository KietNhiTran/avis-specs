"""Unit tests for @tool functions (mocked Cosmos DB)."""
from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from climate_agent.models import SEVERITY_LABELS
from climate_agent.tools import (
    _get_cosmos,
    create_alert,
    init_tools,
    query_weather_data,
    send_simulated_sms,
)


@pytest.fixture(autouse=True)
def mock_cosmos():
    """Wire a MagicMock CosmosService into the tools module."""
    svc = MagicMock()
    init_tools(svc)
    yield svc
    # Reset
    init_tools(None)


# -- query_weather_data -----------------------------------------------------

class TestQueryWeatherData:
    def test_no_observations_returns_zero_severity(self, mock_cosmos):
        mock_cosmos.get_weather_observations.return_value = []
        raw = query_weather_data("VN-CT-codo", 14)
        data = json.loads(raw)
        assert data["severity"] == 0
        assert data["observationDays"] == 0

    def test_heat_observations(self, mock_cosmos):
        mock_cosmos.get_weather_observations.return_value = [
            {
                "id": f"w-{i}",
                "regionId": "VN-CT-codo",
                "date": f"2026-01-{i+1:02d}",
                "timestamp": f"2026-01-{i+1:02d}T00:00:00Z",
                "temperatureCelsius": 40.0,
                "rainfallMm": 1.0,
                "humidityPercent": 60.0,
                "windSpeedKmh": 10.0,
                "weatherScenario": "extreme-heat",
                "alertSeverity": 0,
                "source": "test",
            }
            for i in range(14)
        ]
        raw = query_weather_data("VN-CT-codo", 14)
        data = json.loads(raw)
        assert data["severity"] == 4  # Critical heat
        assert data["hazardType"] == "temperature-heat"
        assert data["observationDays"] == 14


# -- create_alert -----------------------------------------------------------

class TestCreateAlert:
    def test_creates_alert_severity_3(self, mock_cosmos):
        mock_cosmos.create_alert.return_value = {}
        raw = create_alert(
            region_id="VN-CT-codo",
            farmer_id="f-001",
            severity=3,
            hazard_type="flood",
            title="Flood risk alert",
            description="Heavy rainfall detected",
            remediation="Move crops to higher ground",
            source_references='["IRRI Rice Doctor"]',
        )
        data = json.loads(raw)
        assert data["severity"] == 3
        assert data["opsReviewFlag"] is True
        assert data["humanReviewRequired"] is False
        assert data["smsPayload"] is not None

    def test_critical_sets_human_review(self, mock_cosmos):
        mock_cosmos.create_alert.return_value = {}
        raw = create_alert(
            region_id="VN-CT-codo",
            farmer_id="f-001",
            severity=4,
            hazard_type="drought",
            title="Drought alert",
            description="Extended dry period",
            remediation="Irrigate fields",
            source_references="[]",
        )
        data = json.loads(raw)
        assert data["humanReviewRequired"] is True
        assert data["opsReviewFlag"] is True


# -- send_simulated_sms -----------------------------------------------------

class TestSendSimulatedSms:
    def test_returns_sms_record(self):
        raw = send_simulated_sms(
            farmer_id="f-001",
            message="Alert: High temperature detected",
            severity=3,
        )
        data = json.loads(raw)
        assert data["channel"] == "sms-simulated"
        assert data["status"] == "logged"
        assert data["farmerId"] == "f-001"
        assert len(data["message"]) <= 160
