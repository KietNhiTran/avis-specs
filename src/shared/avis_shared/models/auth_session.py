from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class AuthMethod(str, Enum):
    PERSONAL_INFO = "personal_info"
    UNAUTHENTICATED = "unauthenticated"


class FieldMatchResult(BaseModel):
    """Result of a single challenge-field match evaluation."""

    field_name: str = Field(..., alias="fieldName")
    matched: bool = Field(..., alias="matched")
    similarity_score: Optional[float] = Field(
        default=None, alias="similarityScore", description="0.0-1.0 for fuzzy matches"
    )


class AuthSession(BaseModel):
    """Authentication session stored in the conversations container.

    Partition key: /farmerId
    """

    id: str = Field(..., alias="id")
    farmer_id: str = Field(..., alias="farmerId")
    session_id: str = Field(..., alias="sessionId")
    auth_method: AuthMethod = Field(..., alias="authMethod")
    authenticated: bool = Field(default=False, alias="authenticated")
    match_results: list[FieldMatchResult] = Field(
        default_factory=list, alias="matchResults"
    )
    fields_matched_count: int = Field(default=0, alias="fieldsMatchedCount")
    auth_timestamp: datetime = Field(..., alias="authTimestamp")
    correlation_id: Optional[str] = Field(default=None, alias="correlationId")
    ttl: int = Field(default=2592000, alias="ttl", description="30 days in seconds")

    model_config = {"populate_by_name": True}
