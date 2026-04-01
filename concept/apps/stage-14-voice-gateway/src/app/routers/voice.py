"""Voice interaction endpoints.

Handles the full voice pipeline:
1. Initialize session (farmer lookup)
2. Receive audio → STT → Orchestrator → TTS → return audio
"""

import logging
import uuid

from fastapi import APIRouter, HTTPException

from src.app.models import (
    SessionCreateRequest,
    SessionCreateResponse,
    VoiceRequest,
    VoiceResponse,
)
from src.app.services.cosmos_service import (
    get_farmer_profile,
    upsert_conversation,
)
from src.app.services.orchestrator_client import send_to_orchestrator
from src.app.services.speech_service import synthesize_speech, transcribe_audio
from src.app.telemetry import get_tracer

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/voice", tags=["voice"])
tracer = get_tracer()


@router.post("/session", response_model=SessionCreateResponse)
async def create_session(request: SessionCreateRequest) -> SessionCreateResponse:
    """Initialize a new voice session for a farmer.

    Looks up the farmer profile in Cosmos DB and creates a
    conversation session ID for subsequent voice interactions.
    """
    with tracer.start_as_current_span("voice.create_session") as span:
        span.set_attribute("voice.farmer_id", request.farmer_id)

        # Validate farmer exists
        profile = get_farmer_profile(request.farmer_id)
        if profile is None:
            raise HTTPException(
                status_code=404,
                detail=f"Farmer profile not found: {request.farmer_id}",
            )

        session_id = str(uuid.uuid4())
        farmer_name = profile.get("fullName", profile.get("farmerId", ""))

        # Create conversation document in Cosmos DB
        conversation = {
            "id": session_id,
            "farmerId": request.farmer_id,
            "sessionId": session_id,
            "turns": [],
            "metadata": {
                "farmerName": farmer_name,
                "status": "active",
                "agentsInvoked": [],
            },
        }
        upsert_conversation(conversation)

        logger.info(
            "Session created: session=%s, farmer=%s",
            session_id,
            request.farmer_id,
        )
        span.set_attribute("voice.session_id", session_id)

        return SessionCreateResponse(
            sessionId=session_id,
            farmerId=request.farmer_id,
            farmerName=farmer_name,
            message="Session created successfully",
        )


@router.post("/stream", response_model=VoiceResponse)
async def voice_stream(request: VoiceRequest) -> VoiceResponse:
    """Process a voice interaction turn.

    Pipeline:
    1. Decode base64 audio
    2. Speech-to-Text (Vietnamese)
    3. Forward transcribed text to Orchestrator
    4. Text-to-Speech on Orchestrator response
    5. Return audio response
    """
    with tracer.start_as_current_span("voice.stream") as span:
        span.set_attribute("voice.session_id", request.session_id)
        span.set_attribute("voice.farmer_id", request.farmer_id)

        # Step 1+2: STT — transcribe audio to text
        try:
            transcribed_text = transcribe_audio(request.audio_base64)
        except Exception as e:
            logger.error("STT failed: %s", e)
            return VoiceResponse(
                sessionId=request.session_id,
                transcribedText="",
                responseText="Xin lỗi, tôi không nghe rõ. Vui lòng thử lại.",
                audioBase64="",
                success=False,
            )

        if not transcribed_text:
            logger.warning("No speech recognized in audio")
            fallback_text = "Xin lỗi, tôi không nghe rõ. Vui lòng nói lại."
            try:
                fallback_audio = synthesize_speech(fallback_text)
            except Exception:
                fallback_audio = ""

            return VoiceResponse(
                sessionId=request.session_id,
                transcribedText="",
                responseText=fallback_text,
                audioBase64=fallback_audio,
                success=False,
            )

        span.set_attribute("voice.transcribed_length", len(transcribed_text))
        logger.info("Transcribed: %s", transcribed_text[:100])

        # Step 3: Forward to Orchestrator
        try:
            response_text = await send_to_orchestrator(
                farmer_id=request.farmer_id,
                session_id=request.session_id,
                text=transcribed_text,
            )
        except Exception as e:
            logger.error("Orchestrator call failed: %s", e)
            response_text = (
                "Xin lỗi, hệ thống đang gặp sự cố. Vui lòng thử lại sau."
            )

        span.set_attribute("voice.response_length", len(response_text))

        # Step 4: TTS — synthesize response to audio
        try:
            audio_base64 = synthesize_speech(response_text)
        except Exception as e:
            logger.error("TTS failed: %s", e)
            audio_base64 = ""

        # Update conversation in Cosmos DB
        try:
            upsert_conversation({
                "id": request.session_id,
                "farmerId": request.farmer_id,
                "sessionId": request.session_id,
                "lastTurn": {
                    "transcribedText": transcribed_text,
                    "responseText": response_text,
                },
            })
        except Exception as e:
            logger.warning("Failed to update conversation: %s", e)

        return VoiceResponse(
            sessionId=request.session_id,
            transcribedText=transcribed_text,
            responseText=response_text,
            audioBase64=audio_base64,
            success=True,
        )