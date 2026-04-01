"""Pydantic models for Voice Gateway API request/response contracts."""

from typing import Any

from pydantic import BaseModel, Field


# --- Session Models ---


class SessionCreateRequest(BaseModel):
    """Request to initialize a new voice session."""

    farmer_id: str = Field(
        ..., alias="farmerId", description="Farmer identifier for session lookup"
    )


class SessionCreateResponse(BaseModel):
    """Response with new session details."""

    session_id: str = Field(..., alias="sessionId")
    farmer_id: str = Field(..., alias="farmerId")
    farmer_name: str = Field("", alias="farmerName")
    message: str = "Session created"

    model_config = {"populate_by_name": True}


# --- Voice Interaction Models ---


class VoiceRequest(BaseModel):
    """Audio input for voice interaction."""

    session_id: str = Field(..., alias="sessionId")
    farmer_id: str = Field(..., alias="farmerId")
    audio_base64: str = Field(
        ...,
        alias="audioBase64",
        description="Base64-encoded WAV audio (16kHz mono 16-bit PCM)",
    )


class VoiceResponse(BaseModel):
    """Audio output from voice interaction."""

    session_id: str = Field(..., alias="sessionId")
    transcribed_text: str = Field("", alias="transcribedText")
    response_text: str = Field("", alias="responseText")
    audio_base64: str = Field(
        "",
        alias="audioBase64",
        description="Base64-encoded WAV audio response",
    )
    success: bool = True

    model_config = {"populate_by_name": True}


# --- Speaker Verification Models ---


class SpeakerVerifyRequest(BaseModel):
    """Speaker verification request with audio sample."""

    farmer_id: str = Field(..., alias="farmerId")
    audio_base64: str = Field(
        ...,
        alias="audioBase64",
        description="Base64-encoded audio for voiceprint verification",
    )


class SpeakerVerifyResponse(BaseModel):
    """Speaker verification result."""

    farmer_id: str = Field(..., alias="farmerId")
    verified: bool = False
    confidence: float = 0.0
    method: str = "voiceprint"
    message: str = ""

    model_config = {"populate_by_name": True}


class FallbackVerifyRequest(BaseModel):
    """Personal info verification fallback when voiceprint fails."""

    farmer_id: str = Field(..., alias="farmerId")
    full_name: str = Field("", alias="fullName")
    date_of_birth: str = Field("", alias="dateOfBirth")
    address: str = Field("", alias="address")
    phone: str = Field("", alias="phone")
    gov_id_last4: str = Field("", alias="govIdLast4")


class FallbackVerifyResponse(BaseModel):
    """Fallback verification result."""

    farmer_id: str = Field(..., alias="farmerId")
    verified: bool = False
    method: str = "personal-info"
    message: str = ""

    model_config = {"populate_by_name": True}


# --- Health Check Models ---


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "healthy"
    service: str = "voice-gateway"
    checks: dict[str, Any] = Field(default_factory=dict)