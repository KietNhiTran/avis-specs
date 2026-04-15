"""Vietnamese numeral word-to-digit normalization.

Converts spoken Vietnamese number words to digit strings.
Examples:
    'một chín tám năm'  → '1985'
    'không chín không một hai ba bốn năm sáu bảy' → '0901234567'
    '1985'              → '1985' (pass-through)
"""

from __future__ import annotations

import re
import unicodedata

# Vietnamese digit words → digit character
_VIET_DIGIT_MAP: dict[str, str] = {
    "không": "0",
    "một": "1",
    "hai": "2",
    "ba": "3",
    "bốn": "4",
    "bon": "4",  # without diacritics
    "năm": "5",
    "nam": "5",  # without diacritics
    "sáu": "6",
    "sau": "6",
    "bảy": "7",
    "bay": "7",
    "tám": "8",
    "tam": "8",
    "chín": "9",
    "chin": "9",
    # Alternate forms
    "linh": "0",  # used in compound numbers (e.g., hai mươi linh năm = 25)
    "lẻ": "0",
    "le": "0",
    "mốt": "1",  # used after mươi (e.g., hai mươi mốt = 21)
    "mot": "1",
    "nhất": "1",
    "nhat": "1",
    "lăm": "5",  # used after mươi (e.g., hai mươi lăm = 25)
    "lam": "5",
}

# Words to skip (connectors that don't represent digits)
_SKIP_WORDS: set[str] = {"mươi", "muoi", "trăm", "tram", "nghìn", "nghin", "năm"}
# Note: "năm" is both "5" and "year" — handled contextually


def _normalize_unicode(text: str) -> str:
    """Normalize Unicode to NFC form for consistent matching."""
    return unicodedata.normalize("NFC", text.strip().lower())


def normalize_vietnamese_number(text: str) -> str:
    """Convert Vietnamese spoken number words to a digit string.

    Strategy: simple digit-by-digit mapping. Each Vietnamese word maps to
    one digit. This handles the common case where farmers speak digits
    individually (e.g., 'một chín tám năm' for 1985, or phone numbers
    digit-by-digit).

    For pure digit strings or mixed input, extracts and returns only digits.
    """
    text = _normalize_unicode(text)

    # If already all digits (possibly with spaces/dashes), just extract digits
    digits_only = re.sub(r"[^0-9]", "", text)
    if digits_only and not any(c.isalpha() for c in text):
        return digits_only

    # Split into words and map each
    words = text.split()
    result: list[str] = []

    for word in words:
        # Clean punctuation
        clean = re.sub(r"[^\w]", "", word)
        if not clean:
            continue

        # If it's a raw digit, keep it
        if clean.isdigit():
            result.append(clean)
            continue

        # Look up in Vietnamese digit map
        digit = _VIET_DIGIT_MAP.get(clean)
        if digit is not None:
            result.append(digit)
        # Skip connector words (mươi, trăm, etc.) — they don't add a digit
        # in digit-by-digit mode. Unknown words are ignored.

    return "".join(result)


def strip_phone_format(phone: str) -> str:
    """Strip formatting from a phone number, keeping only digits.

    Handles: spaces, dashes, dots, parentheses, leading +84 → 0.
    """
    phone = phone.strip()
    # Replace +84 country code with leading 0
    if phone.startswith("+84"):
        phone = "0" + phone[3:]
    return re.sub(r"[^0-9]", "", phone)


def strip_id_format(national_id: str) -> str:
    """Strip formatting from a national ID, keeping only digits."""
    return re.sub(r"[^0-9]", "", national_id.strip())
