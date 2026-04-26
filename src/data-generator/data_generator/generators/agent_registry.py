"""Generate agent registry entries for the A2A agent card schema.

Seeds 4 agent cards: orchestrator, climate-risk, market-intelligence,
agronomic-advisory (planned status).
"""

from __future__ import annotations

from datetime import datetime, timezone

CONTAINER_NAME = "agent-registry"

_NOW = datetime.now(timezone.utc).isoformat()


def generate() -> list[dict]:
    """Return 4 agent registry documents matching A2A Agent Card schema."""
    return [
        {
            "id": "agent-orchestrator",
            "agentId": "agent-orchestrator",
            "name": "AVIS Orchestrator Agent",
            "description": "Central orchestrator that routes farmer requests to specialised agents, manages conversation flow, and coordinates multi-agent workflows.",
            "version": "0.1.0",
            "status": "active",
            "capabilities": [
                "conversation-routing",
                "farmer-verification",
                "multi-agent-coordination",
                "buyer-seller-matching",
            ],
            "endpoint": "https://zd-ca-orchestrator-dev-sea.internal",
            "protocol": "a2a-wrapper",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "farmerId": {"type": "string"},
                    "message": {"type": "string"},
                    "language": {"type": "string", "default": "vi-VN"},
                },
                "required": ["farmerId", "message"],
            },
            "registeredAt": _NOW,
            "lastHeartbeat": _NOW,
        },
        {
            "id": "agent-climate-risk",
            "agentId": "agent-climate-risk",
            "name": "Climate Risk Alert Agent",
            "description": "Monitors weather data across regions and generates severity-classified alerts with agronomic remediation advice using RAG knowledge base.",
            "version": "0.1.0",
            "status": "active",
            "capabilities": [
                "weather-monitoring",
                "climate-risk-assessment",
                "alert-generation",
                "agronomic-remediation",
            ],
            "endpoint": "https://zd-ca-climate-dev-sea.internal",
            "protocol": "a2a-wrapper",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "regionId": {"type": "string"},
                    "farmerId": {"type": "string"},
                },
                "required": ["regionId"],
            },
            "registeredAt": _NOW,
            "lastHeartbeat": _NOW,
        },
        {
            "id": "agent-market-intelligence",
            "agentId": "agent-market-intelligence",
            "name": "Market Intelligence Agent",
            "description": "Analyses rice market prices, identifies trends, and provides pricing recommendations for farmers and buyer-seller matching.",
            "version": "0.1.0",
            "status": "active",
            "capabilities": [
                "price-analysis",
                "market-trends",
                "buyer-matching",
                "price-recommendations",
            ],
            "endpoint": "https://zd-ca-market-dev-sea.internal",
            "protocol": "a2a-wrapper",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "regionId": {"type": "string"},
                    "varietyCode": {"type": "string"},
                },
                "required": ["regionId"],
            },
            "registeredAt": _NOW,
            "lastHeartbeat": _NOW,
        },
        {
            "id": "agent-agronomic-advisory",
            "agentId": "agent-agronomic-advisory",
            "name": "Agronomic Advisory Agent",
            "description": "Provides personalised crop management advice based on growth stage, local conditions, and RAG knowledge base of FAO/IRRI best practices.",
            "version": "0.1.0",
            "status": "planned",
            "capabilities": [
                "crop-stage-guidance",
                "pest-disease-identification",
                "fertiliser-recommendations",
                "harvest-timing",
            ],
            "endpoint": None,
            "protocol": "a2a-wrapper",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "farmerId": {"type": "string"},
                    "cropVariety": {"type": "string"},
                    "growthStage": {"type": "string"},
                },
                "required": ["farmerId"],
            },
            "registeredAt": _NOW,
            "lastHeartbeat": None,
        },
    ]
