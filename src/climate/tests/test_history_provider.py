"""Tests for HistoryProvider wiring and session management."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from climate_agent.models import AssessRequest, RiskAssessmentResponse, AssessmentMetadata


class TestAssessRequestSessionId:
    """Verify AssessRequest accepts optional sessionId."""

    def test_without_session_id(self):
        req = AssessRequest(farmerId="f-001", regionId="VN-CT-codo")
        assert req.session_id is None

    def test_with_session_id(self):
        req = AssessRequest(
            farmerId="f-001",
            regionId="VN-CT-codo",
            sessionId="sess-abc-123",
        )
        assert req.session_id == "sess-abc-123"

    def test_python_name_session_id(self):
        req = AssessRequest(
            farmer_id="f-001",
            region_id="VN-CT-codo",
            session_id="sess-abc-123",
        )
        assert req.session_id == "sess-abc-123"


class TestRiskAssessmentResponseSessionId:
    """Verify RiskAssessmentResponse includes sessionId."""

    def test_session_id_in_response(self):
        resp = RiskAssessmentResponse(
            alertId="alert-001",
            sessionId="sess-abc-123",
            regionId="VN-CT-codo",
            farmerId="f-001",
            severity=3,
            severityLabel="High",
            hazardType="flood",
            title="Flood Alert",
            description="Heavy rain",
            remediation="Move crops",
            metadata=AssessmentMetadata(
                confidenceScore=0.85,
                llmTokensUsed=100,
                processingTimeMs=500,
            ),
            timestamp="2026-01-01T00:00:00Z",
        )
        assert resp.session_id == "sess-abc-123"

    def test_session_id_default_none(self):
        resp = RiskAssessmentResponse(
            alertId="alert-001",
            regionId="VN-CT-codo",
            farmerId="f-001",
            severity=1,
            severityLabel="Low",
            hazardType="drought",
            title="T",
            description="D",
            remediation="R",
            metadata=AssessmentMetadata(
                confidenceScore=0.5,
                llmTokensUsed=50,
                processingTimeMs=200,
            ),
            timestamp="2026-01-01T00:00:00Z",
        )
        assert resp.session_id is None

    def test_serialisation_uses_camel_case(self):
        resp = RiskAssessmentResponse(
            alertId="alert-001",
            sessionId="sess-abc-123",
            regionId="VN-CT-codo",
            farmerId="f-001",
            severity=3,
            severityLabel="High",
            hazardType="flood",
            title="T",
            description="D",
            remediation="R",
            metadata=AssessmentMetadata(
                confidenceScore=0.85,
                llmTokensUsed=100,
                processingTimeMs=500,
            ),
            timestamp="2026-01-01T00:00:00Z",
        )
        data = resp.model_dump(by_alias=True)
        assert data["sessionId"] == "sess-abc-123"


class TestBuildAgentHistoryProvider:
    """Verify build_agent wires CosmosHistoryProvider."""

    @patch("climate_agent.agent.Agent")
    @patch("climate_agent.agent.AsyncDefaultAzureCredential")
    @patch("climate_agent.agent.DefaultAzureCredential")
    @patch("climate_agent.agent.CosmosHistoryProvider")
    @patch("climate_agent.agent.AzureAISearchContextProvider")
    @patch("climate_agent.agent.FoundryChatClient")
    @patch("climate_agent.agent.get_settings")
    def test_history_provider_passed_to_agent(
        self,
        mock_settings,
        mock_client_cls,
        mock_search_cls,
        mock_history_cls,
        mock_default_cred,
        mock_async_cred,
        mock_agent_cls,
    ):
        settings = MagicMock()
        settings.foundry_project_endpoint = "https://endpoint"
        settings.foundry_model = "gpt-4.1"
        settings.azure_search_endpoint = "https://search"
        settings.azure_search_index_name = "avis-rag-knowledge"
        settings.azure_search_azure_openai_resource_url = "https://ai"
        settings.azure_search_embedding_model = "text-embedding-3-large"
        settings.retrieval_reasoning_effort = "medium"
        settings.agent_name = "ClimateRiskAgent"
        settings.cosmos_endpoint = "https://cosmos"
        settings.cosmos_database = "avis-db"
        settings.cosmos_history_container = "conversation-history"
        mock_settings.return_value = settings

        from climate_agent.agent import build_agent

        agent = build_agent()

        # Verify CosmosHistoryProvider was created with correct params
        mock_history_cls.assert_called_once()
        call_kwargs = mock_history_cls.call_args
        assert call_kwargs.kwargs["endpoint"] == "https://cosmos"
        assert call_kwargs.kwargs["database_name"] == "avis-db"
        assert call_kwargs.kwargs["container_name"] == "conversation-history"
        assert call_kwargs.kwargs["store_inputs"] is True
        assert call_kwargs.kwargs["store_outputs"] is True
        assert call_kwargs.kwargs["load_messages"] is True

        # Verify Agent was constructed with history_provider in context_providers
        mock_agent_cls.assert_called_once()
        agent_kwargs = mock_agent_cls.call_args.kwargs
        context_providers = agent_kwargs["context_providers"]
        assert len(context_providers) == 2
        assert context_providers[1] is mock_history_cls.return_value
