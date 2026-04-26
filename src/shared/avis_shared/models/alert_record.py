"""Alert record Cosmos DB document model."""
from __future__ import annotations

from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class AlertRecord(BaseModel):
    """Alert record document for the alert-records container.

    Partition key: /regionId
    Used by climate agent, market agent, and the operations dashboard.
    """

    id: str = Field(default_factory=lambda: f"alert-{uuid4().hex[:12]}")
    region_id: str = Field(..., alias="regionId")
    farmer_id: str = Field(..., alias="farmerId")
    alert_type: str = Field(default="climate", alias="alertType")
    severity: int
    severity_label: str = Field(..., alias="severityLabel")
    hazard_type: str = Field(..., alias="hazardType")
    title: str
    description: str
    remediation: str
    source_references: list[str] = Field(default_factory=list, alias="sourceReferences")
    sms_payload: Optional[str] = Field(default=None, alias="smsPayload")
    human_review_required: bool = Field(default=False, alias="humanReviewRequired")
    ops_review_flag: bool = Field(default=False, alias="opsReviewFlag")
    correlation_id: str = Field(default_factory=lambda: str(uuid4()), alias="correlationId")
    confidence_score: float = Field(default=0.0, alias="confidenceScore")
    llm_tokens_used: int = Field(default=0, alias="llmTokensUsed")
    triggered_at: str = Field(default="", alias="triggeredAt")
    status: str = "active"
    created_at: str = Field(default="", alias="createdAt")

    model_config = {"populate_by_name": True}

    def to_cosmos_dict(self) -> dict:
        """Serialize for Cosmos DB write (camelCase keys)."""
        return self.model_dump(by_alias=True)
