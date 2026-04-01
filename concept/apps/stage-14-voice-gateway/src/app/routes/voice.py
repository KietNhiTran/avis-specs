"""Voice interaction API routes."""

import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status

from src.app.models import (
    FallbackVerifyRequest,
    FallbackVerifyResponse,
    OrchestratorRequest,
    SessionCreateRequest,
    SessionCreateResponse,
    SpeakerVerifyRequest,
    SpeakerVerifyResponse,
    VoiceRequest,
    VoiceResponse,
)
from src.app.services.orchestrator_client import send_to_orchestrator
from src.app.services.speech_service import synthesize_speech, transcribe_audio
from src.app.services.verification_service import (
    verify_by_personal_info,
    verify_by_voiceprint,
)
from src.app.telemetry import get_tracer

logger = logging.getLogger(__name__)
tracer = get_tracer()
router = APIRouter(prefix="/voice", tags=["voice"])


@router.post("/session", response_model=SessionCreateResponse)
async def create_session(request: SessionCreateRequest) -> SessionCreateResponse:
    """Initialize a new voice session.

    Creates a session ID for tracking the voice interaction lifecycle.
    """
    session_id = str(uuid.uuid4())
    logger.info("Created voice session: session=%s, farmer=%s", session_id, request.farmer_id)

    return SessionCreateResponse(
        session_id=session_id,
        farmer_id=request.farmer_id,
        status="created",
        created_at=datetime.now(timezone.utc),
    )


@router.post("/stream", response_model=VoiceResponse)
async def process_voice(request: VoiceRequest) -> VoiceResponse:
    """Process a voice interaction turn.

    Pipeline: audio → STT → Orchestrator → TTS → audio response.

    This endpoint handles a single turn of the voice conversation:
    1. Transcribes the farmer's audio input to text
    2. Sends the text to the Orchestrator Agent
    3. Synthesizes the agent's response to audio
    4. Returns both text and audio
    """
    with tracer.start_as_current_span("voice.process_turn") as span:
        span.set_attribute("session_id", request.session_id)
        span.set_attribute("farmer_id", request.farmer_id)

        # Step 1: Speech-to-Text
        transcript = _transcribe(request.audio_base64)
        if not transcript:
            return _empty_response(request, "Could not recognize speech. Please try again.")

        span.set_attribute("transcript_length", len(transcript))
        logger.info("Transcribed: session=%s, text_len=%d", request.session_id, len(transcript))

        # Step 2: Forward to Orchestrator
        orchestrator_response = await _forward_to_orchestrator(
            farmer_id=request.farmer_id,
            session_id=request.session_id,
            text=transcript,
        )

        response_text = orchestrator_response.response_text
        agents_invoked = orchestrator_response.agents_invoked

        # Step 3: Text-to-Speech
        audio_response = _synthesize(response_text)

        return VoiceResponse(
            session_id=request.session_id,
            farmer_id=request.farmer_id,
            transcript=transcript,
            response_text=response_text,
            audio_base64=audio_response,
            agents_invoked=agents_invoked,
        )


@router.post("/verify", response_model=SpeakerVerifyResponse)
async def verify_speaker_endpoint(request: SpeakerVerifyRequest) -> SpeakerVerifyResponse:
    """Verify farmer identity using speaker voiceprint."""
    return verify_by_voiceprint(request)


@router.post("/verify/fallback", response_model=FallbackVerifyResponse)
async def verify_fallback_endpoint(request: FallbackVerifyRequest) -> FallbackVerifyResponse:
    """Verify farmer identity using personal information (fallback)."""
    return verify_by_personal_info(request)


def _transcribe(audio_base64: str) -> str:
    """Transcribe audio to text. Returns empty string on failure."""
    try:
        return transcribe_audio(audio_base64)
    except Exception as e:
        logger.error("Transcription failed: %s", e)
        return ""


async def _forward_to_orchestrator(farmer_id: str, session_id: str, text: str):
    """Send transcribed text to the Orchestrator Agent."""
    try:
        orchestrator_request = OrchestratorRequest(
            farmer_id=farmer_id,
            session_id=session_id,
            text=text,
            language="vi-VN",
        )
        return await send_to_orchestrator(orchestrator_request)
    except Exception as e:
        logger.error("Orchestrator call failed: %s", e)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to communicate with the orchestrator agent",
        )


def _synthesize(text: str) -> str:
    """Synthesize text to audio. Returns empty string on failure."""
    try:
        return synthesize_speech(text)
    except Exception as e:
        logger.error("Speech synthesis failed: %s", e)
        return ""


def _empty_response(request: VoiceRequest, fallback_text: str) -> VoiceResponse:
    """Create an empty/fallback voice response when STT fails."""
    audio = _synthesize(fallback_text)
    return VoiceResponse(
        session_id=request.session_id,
        transcribed_text="",
        response_text=fallback_text,
        audio_base64=audio,
        success=False,
    )