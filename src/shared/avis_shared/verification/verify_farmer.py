"""Farmer personal-info verification logic.

Evaluates challenge answers against stored farmer profile data.
Used by the Voice Live API verify_farmer function calling tool.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from avis_shared.models.auth_session import AuthMethod, FieldMatchResult
from avis_shared.models.farmer_profile import PersonalVerification
from avis_shared.verification.fuzzy_match import fuzzy_match
from avis_shared.verification.normalization import (
    normalize_vietnamese_number,
    strip_id_format,
    strip_phone_format,
)

# Configurable thresholds via environment variables
DEFAULT_SIMILARITY_THRESHOLD = 0.80
DEFAULT_REQUIRED_PASS = 2


def _get_similarity_threshold() -> float:
    raw = os.environ.get("VERIFY_SIMILARITY_THRESHOLD")
    if raw:
        return float(raw)
    return DEFAULT_SIMILARITY_THRESHOLD


def _get_required_pass() -> int:
    raw = os.environ.get("VERIFY_REQUIRED_PASS")
    if raw:
        return int(raw)
    return DEFAULT_REQUIRED_PASS


@dataclass
class VerificationResult:
    """Outcome of a personal-info verification attempt."""

    authenticated: bool
    auth_method: AuthMethod
    fields_matched_count: int
    match_results: list[FieldMatchResult] = field(default_factory=list)
    farmer_id: str | None = None


def verify_farmer(
    stored: PersonalVerification,
    farmer_id: str,
    *,
    birthday_answer: str | None = None,
    village_answer: str | None = None,
    national_id_answer: str | None = None,
    phone_answer: str | None = None,
    similarity_threshold: float | None = None,
    required_pass: int | None = None,
) -> VerificationResult:
    """Evaluate challenge answers against a stored farmer profile.

    At least 3 answers should be provided. The farmer passes if they match
    at least `required_pass` of the answered fields.

    Args:
        stored: PersonalVerification data from Cosmos DB farmer-profiles.
        farmer_id: The farmer's ID for the result record.
        birthday_answer: Farmer's spoken birthday (year or full date).
        village_answer: Farmer's spoken village name.
        national_id_answer: Farmer's spoken national ID.
        phone_answer: Farmer's spoken phone number.
        similarity_threshold: Override for fuzzy match threshold.
        required_pass: Override for minimum fields to pass.

    Returns:
        VerificationResult with match details.
    """
    if similarity_threshold is None:
        similarity_threshold = _get_similarity_threshold()
    if required_pass is None:
        required_pass = _get_required_pass()

    match_results: list[FieldMatchResult] = []

    # --- Birthday: exact match after normalization ---
    if birthday_answer is not None:
        normalized_answer = normalize_vietnamese_number(birthday_answer)
        normalized_stored = normalize_vietnamese_number(stored.birthday)
        # Support partial match: if farmer says "1985" and stored is "1985-06-15"
        matched = (
            normalized_answer == normalized_stored
            or normalized_stored.startswith(normalized_answer)
            or normalized_answer.startswith(normalized_stored)
        )
        match_results.append(
            FieldMatchResult(
                fieldName="birthday",
                matched=matched,
                similarityScore=1.0 if matched else 0.0,
            )
        )

    # --- Village: fuzzy match ---
    if village_answer is not None:
        matched, score = fuzzy_match(
            village_answer, stored.village, threshold=similarity_threshold
        )
        match_results.append(
            FieldMatchResult(
                fieldName="village",
                matched=matched,
                similarityScore=score,
            )
        )

    # --- National ID: exact match after stripping ---
    if national_id_answer is not None and stored.national_id is not None:
        normalized_answer = strip_id_format(
            normalize_vietnamese_number(national_id_answer)
        )
        normalized_stored = strip_id_format(stored.national_id)
        matched = normalized_answer == normalized_stored
        match_results.append(
            FieldMatchResult(
                fieldName="nationalId",
                matched=matched,
                similarityScore=1.0 if matched else 0.0,
            )
        )

    # --- Phone number: exact match after stripping ---
    if phone_answer is not None and stored.phone_number is not None:
        normalized_answer = strip_phone_format(
            normalize_vietnamese_number(phone_answer)
        )
        normalized_stored = strip_phone_format(stored.phone_number)
        matched = normalized_answer == normalized_stored
        match_results.append(
            FieldMatchResult(
                fieldName="phoneNumber",
                matched=matched,
                similarityScore=1.0 if matched else 0.0,
            )
        )

    fields_matched = sum(1 for r in match_results if r.matched)
    authenticated = fields_matched >= required_pass

    return VerificationResult(
        authenticated=authenticated,
        auth_method=AuthMethod.PERSONAL_INFO if authenticated else AuthMethod.UNAUTHENTICATED,
        fields_matched_count=fields_matched,
        match_results=match_results,
        farmer_id=farmer_id,
    )
