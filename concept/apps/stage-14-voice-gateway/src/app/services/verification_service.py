"""Farmer identity verification service combining voiceprint and fallback methods."""

import logging

from src.app.models import (
    FallbackVerifyRequest,
    FallbackVerifyResponse,
    SpeakerVerifyRequest,
    SpeakerVerifyResponse,
    VerificationResult,
)
from src.app.services.cosmos_service import get_farmer_profile
from src.app.services.speech_service import verify_speaker
from src.app.telemetry import get_tracer

logger = logging.getLogger(__name__)
tracer = get_tracer()


def verify_by_voiceprint(request: SpeakerVerifyRequest) -> SpeakerVerifyResponse:
    """Verify farmer identity using speaker voiceprint.

    Looks up the farmer's voiceprint ID from Cosmos DB and verifies
    the provided audio against the enrolled voiceprint.
    """
    with tracer.start_as_current_span("verification.voiceprint") as span:
        span.set_attribute("farmer_id", request.farmer_id)

        profile = get_farmer_profile(request.farmer_id)
        if profile is None:
            logger.warning("Farmer not found for voiceprint verification: %s", request.farmer_id)
            return SpeakerVerifyResponse(
                farmer_id=request.farmer_id,
                result=VerificationResult.ERROR,
                confidence=0.0,
                message="Farmer profile not found",
            )

        voiceprint_id = profile.get("voiceprintId", "")
        if not voiceprint_id:
            logger.info("No voiceprint enrolled for farmer %s, fallback required", request.farmer_id)
            return SpeakerVerifyResponse(
                farmer_id=request.farmer_id,
                result=VerificationResult.REJECTED,
                confidence=0.0,
                message="No voiceprint enrolled. Please use fallback verification.",
            )

        accepted, confidence = verify_speaker(request.audio_base64, voiceprint_id)

        if accepted:
            return SpeakerVerifyResponse(
                farmer_id=request.farmer_id,
                result=VerificationResult.ACCEPTED,
                confidence=confidence,
                message="Speaker verified successfully",
            )
        else:
            return SpeakerVerifyResponse(
                farmer_id=request.farmer_id,
                result=VerificationResult.REJECTED,
                confidence=confidence,
                message="Speaker verification failed. Please use fallback verification.",
            )


def verify_by_personal_info(request: FallbackVerifyRequest) -> FallbackVerifyResponse:
    """Verify farmer identity using personal information as fallback.

    Checks provided information against the stored farmer profile.
    At least 2 of 5 fields must match for verification to succeed.
    """
    with tracer.start_as_current_span("verification.fallback") as span:
        span.set_attribute("farmer_id", request.farmer_id)

        profile = get_farmer_profile(request.farmer_id)
        if profile is None:
            return FallbackVerifyResponse(
                farmer_id=request.farmer_id,
                verified=False,
                message="Farmer profile not found",
            )

        matches = _count_matching_fields(request, profile)
        span.set_attribute("verification.matches", matches)

        # Require at least 2 matching fields for verification
        min_matches = 2
        verified = matches >= min_matches

        if verified:
            logger.info("Fallback verification succeeded for farmer %s (%d matches)",
                        request.farmer_id, matches)
        else:
            logger.warning("Fallback verification failed for farmer %s (%d matches, need %d)",
                           request.farmer_id, matches, min_matches)

        return FallbackVerifyResponse(
            farmer_id=request.farmer_id,
            verified=verified,
            message=f"Verified with {matches} matching fields" if verified
                    else f"Verification failed. Only {matches} fields matched (need {min_matches}).",
        )


def _count_matching_fields(request: FallbackVerifyRequest, profile: dict) -> int:
    """Count how many personal info fields match the stored profile."""
    matches = 0
    field_mappings = [
        (request.full_name, profile.get("fullName", "")),
        (request.date_of_birth, profile.get("dateOfBirth", "")),
        (request.address, profile.get("address", "")),
        (request.phone_number, profile.get("phoneNumber", "")),
        (request.government_id, profile.get("governmentId", "")),
    ]

    for provided, stored in field_mappings:
        if provided and stored and provided.strip().lower() == stored.strip().lower():
            matches += 1

    return matches