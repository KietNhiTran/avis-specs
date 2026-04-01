"""Azure AI Speech service integration for STT, TTS, and Speaker Verification.

Authentication strategy:
- STT and TTS: AAD token via managed identity (DefaultAzureCredential)
- Speaker Verification: Subscription key from Key Vault (AAD not supported by SDK)
"""

import base64
import logging
import tempfile
from typing import Tuple

import azure.cognitiveservices.speech as speechsdk

from src.app.config import get_settings
from src.app.identity import get_credential
from src.app.services.keyvault_service import get_speech_service_key
from src.app.telemetry import get_tracer

logger = logging.getLogger(__name__)
tracer = get_tracer()


def _get_aad_token() -> str:
    """Obtain an AAD token for the Speech service using managed identity."""
    credential = get_credential()
    token = credential.get_token("https://cognitiveservices.azure.com/.default")
    return token.token


def _get_speech_config_with_token() -> speechsdk.SpeechConfig:
    """Create SpeechConfig using AAD token auth (for STT/TTS).

    Managed identity provides the token — no keys needed.
    """
    settings = get_settings()
    token = _get_aad_token()

    speech_config = speechsdk.SpeechConfig(
        auth_token=token,
        region=settings.speech_region,
    )

    speech_config.speech_recognition_language = settings.stt_language
    speech_config.speech_synthesis_voice_name = settings.tts_voice
    return speech_config


def _get_speech_config_with_key() -> speechsdk.SpeechConfig:
    """Create SpeechConfig using subscription key from Key Vault.

    Required for Speaker Verification which does not support AAD auth.
    The key is retrieved from Key Vault via managed identity — never
    stored in env vars or code.
    """
    settings = get_settings()
    key = get_speech_service_key()
    speech_config = speechsdk.SpeechConfig(
        subscription=key,
        region=settings.speech_region,
    )
    return speech_config


def transcribe_audio(audio_base64: str) -> str:
    """Convert speech audio to text using Azure AI Speech STT.

    Uses AAD token authentication via managed identity.

    Args:
        audio_base64: Base64-encoded WAV audio (16kHz, mono, 16-bit PCM).

    Returns:
        Transcribed text string. Empty string if recognition fails.
    """
    with tracer.start_as_current_span("speech.transcribe") as span:
        settings = get_settings()
        span.set_attribute("speech.language", settings.stt_language)

        try:
            audio_bytes = base64.b64decode(audio_base64)
            speech_config = _get_speech_config_with_token()

            with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as tmp:
                tmp.write(audio_bytes)
                tmp.flush()

                audio_config = speechsdk.AudioConfig(filename=tmp.name)
                recognizer = speechsdk.SpeechRecognizer(
                    speech_config=speech_config,
                    audio_config=audio_config,
                )

                result = recognizer.recognize_once()

            if result.reason == speechsdk.ResultReason.RecognizedSpeech:
                logger.info(
                    "STT success: recognized %d characters", len(result.text)
                )
                span.set_attribute("speech.recognized", True)
                span.set_attribute("speech.text_length", len(result.text))
                return result.text

            if result.reason == speechsdk.ResultReason.NoMatch:
                logger.warning("STT: no speech recognized in audio")
                span.set_attribute("speech.recognized", False)
                return ""

            cancellation = result.cancellation_details
            logger.error(
                "STT cancelled: reason=%s, detail=%s",
                cancellation.reason,
                cancellation.error_details,
            )
            span.set_attribute("speech.error", str(cancellation.reason))
            return ""

        except Exception as e:
            logger.error("STT error: %s", e)
            span.record_exception(e)
            raise


def synthesize_speech(text: str) -> str:
    """Convert text to speech audio using Azure AI Speech TTS.

    Uses AAD token authentication via managed identity.

    Args:
        text: Text to synthesize into speech (Vietnamese).

    Returns:
        Base64-encoded WAV audio string.
    """
    with tracer.start_as_current_span("speech.synthesize") as span:
        settings = get_settings()
        span.set_attribute("speech.voice", settings.tts_voice)
        span.set_attribute("speech.text_length", len(text))

        try:
            speech_config = _get_speech_config_with_token()
            speech_config.set_speech_synthesis_output_format(
                speechsdk.SpeechSynthesisOutputFormat.Riff16Khz16BitMonoPcm
            )

            synthesizer = speechsdk.SpeechSynthesizer(
                speech_config=speech_config,
                audio_config=None,  # Return audio data in memory
            )

            result = synthesizer.speak_text(text)

            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                audio_data = result.audio_data
                audio_base64 = base64.b64encode(audio_data).decode("utf-8")
                logger.info(
                    "TTS success: generated %d bytes of audio", len(audio_data)
                )
                span.set_attribute("speech.audio_bytes", len(audio_data))
                return audio_base64

            cancellation = result.cancellation_details
            logger.error(
                "TTS cancelled: reason=%s, detail=%s",
                cancellation.reason,
                cancellation.error_details,
            )
            span.set_attribute("speech.error", str(cancellation.reason))
            return ""

        except Exception as e:
            logger.error("TTS error: %s", e)
            span.record_exception(e)
            raise


def verify_speaker(audio_base64: str, voiceprint_id: str) -> Tuple[bool, float]:
    """Verify a speaker against an enrolled voiceprint.

    Uses subscription key auth from Key Vault — Speaker Verification
    does not support AAD tokens in the Speech SDK.

    Args:
        audio_base64: Base64-encoded audio of the speaker.
        voiceprint_id: The enrolled voiceprint profile ID from Cosmos DB.

    Returns:
        Tuple of (is_accepted, confidence_score).
    """
    with tracer.start_as_current_span("speech.speaker_verify") as span:
        span.set_attribute("speech.voiceprint_id", voiceprint_id)

        try:
            speech_config = _get_speech_config_with_key()
            audio_bytes = base64.b64decode(audio_base64)

            with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as tmp:
                tmp.write(audio_bytes)
                tmp.flush()

                audio_config = speechsdk.AudioConfig(filename=tmp.name)

                verifier = speechsdk.SpeakerVerificationModel.from_profile_id(
                    voiceprint_id
                )
                recognizer = speechsdk.SpeakerRecognizer(
                    speech_config=speech_config,
                    audio_config=audio_config,
                )

                result = recognizer.recognize_once(model=verifier)

            if result.reason == speechsdk.ResultReason.RecognizedSpeaker:
                confidence = result.score if hasattr(result, "score") else 0.8
                accepted = confidence >= 0.5
                logger.info(
                    "Speaker verification: accepted=%s, confidence=%.2f",
                    accepted,
                    confidence,
                )
                span.set_attribute("speech.verify_accepted", accepted)
                span.set_attribute("speech.verify_confidence", confidence)
                return accepted, confidence

            logger.warning(
                "Speaker verification failed: reason=%s",
                result.reason,
            )
            span.set_attribute("speech.verify_accepted", False)
            return False, 0.0

        except Exception as e:
            logger.error("Speaker verification error: %s", e)
            span.record_exception(e)
            raise