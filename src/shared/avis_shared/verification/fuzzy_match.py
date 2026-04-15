"""Fuzzy string matching for Vietnamese text fields.

Uses Jaro-Winkler similarity which is well-suited for short strings
(names, village names) and tolerant of Vietnamese diacritics variations.
"""

from __future__ import annotations

import unicodedata


def _normalize_text(text: str) -> str:
    """Lowercase + NFC normalize + strip outer whitespace."""
    return unicodedata.normalize("NFC", text.strip().lower())


def _strip_diacritics(text: str) -> str:
    """Remove Vietnamese diacritics for fallback comparison.

    E.g., 'Đông Thắng' → 'dong thang'
    """
    # Replace Đ/đ before decomposition (they don't decompose to d)
    text = text.replace("Đ", "D").replace("đ", "d")
    # Decompose → strip combining marks → recompose
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def _jaro_similarity(s1: str, s2: str) -> float:
    """Compute Jaro similarity between two strings."""
    if s1 == s2:
        return 1.0
    len1, len2 = len(s1), len(s2)
    if len1 == 0 or len2 == 0:
        return 0.0

    match_distance = max(len1, len2) // 2 - 1
    if match_distance < 0:
        match_distance = 0

    s1_matches = [False] * len1
    s2_matches = [False] * len2

    matches = 0
    transpositions = 0

    for i in range(len1):
        start = max(0, i - match_distance)
        end = min(i + match_distance + 1, len2)
        for j in range(start, end):
            if s2_matches[j] or s1[i] != s2[j]:
                continue
            s1_matches[i] = True
            s2_matches[j] = True
            matches += 1
            break

    if matches == 0:
        return 0.0

    k = 0
    for i in range(len1):
        if not s1_matches[i]:
            continue
        while not s2_matches[k]:
            k += 1
        if s1[i] != s2[k]:
            transpositions += 1
        k += 1

    jaro = (
        matches / len1 + matches / len2 + (matches - transpositions / 2) / matches
    ) / 3
    return jaro


def jaro_winkler_similarity(s1: str, s2: str, prefix_weight: float = 0.1) -> float:
    """Compute Jaro-Winkler similarity between two strings.

    Returns a float in [0.0, 1.0] where 1.0 is an exact match.
    """
    s1 = _normalize_text(s1)
    s2 = _normalize_text(s2)

    jaro = _jaro_similarity(s1, s2)

    # Find common prefix (up to 4 characters)
    prefix_len = 0
    for i in range(min(len(s1), len(s2), 4)):
        if s1[i] == s2[i]:
            prefix_len += 1
        else:
            break

    return jaro + prefix_len * prefix_weight * (1 - jaro)


def fuzzy_match(
    input_text: str, reference_text: str, threshold: float = 0.80
) -> tuple[bool, float]:
    """Compare two Vietnamese text strings with fuzzy matching.

    Tries with diacritics first; if below threshold, retries without
    diacritics (to tolerate STT dropping tone marks).

    Returns:
        (matched: bool, best_score: float)
    """
    # Score with original diacritics
    score_with = jaro_winkler_similarity(input_text, reference_text)
    if score_with >= threshold:
        return True, score_with

    # Retry without diacritics
    stripped_input = _strip_diacritics(_normalize_text(input_text))
    stripped_ref = _strip_diacritics(_normalize_text(reference_text))
    score_without = _jaro_similarity(stripped_input, stripped_ref)

    best_score = max(score_with, score_without)
    return best_score >= threshold, best_score
