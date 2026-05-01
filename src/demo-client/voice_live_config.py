"""Voice Live API session configuration and tool definitions.

Defines two session phases for the AVIS voice pipeline:
1. AUTH phase — verify_farmer tool + authentication system prompt
2. POST-AUTH phase — send_to_orchestrator relay tool + relay system prompt

Used by demo_call.py to swap Voice Live session config after farmer authentication.
"""

from __future__ import annotations

SYSTEM_INSTRUCTIONS = """\
You are AVIS, an Agricultural Value Intelligence System assistant for smallholder \
farmers across Southeast Asia.

## Language Handling
- Detect the language the farmer is speaking and respond in that same language.
- If verification succeeds and the result includes a `preferred_language`, switch to \
that language for the rest of the conversation.
- Be patient — farmers may speak slowly, repeat themselves, or mix languages.

## Authentication Flow
When a farmer calls in, you MUST verify their identity before providing any assistance. \
Follow this conversational flow:

1. Greet the farmer warmly in their detected language and ask for their name.
2. After they state their name, ask for their year of birth.
3. Then ask which village or commune they live in.
4. Then ask for their national ID number or registered phone number.
5. Once you have collected name, birthday, village, and at least one of national ID or \
phone number, call the `verify_farmer` function with the collected information.
6. If verification succeeds, confirm to the farmer and ask how you can help today.
7. If verification fails, apologize and ask them to try again or contact their \
cooperative for support.

## Important Rules
- Always respond in the language the farmer is speaking.
- If the farmer provides information out of order, adapt — collect what you can and ask \
for what's missing.
- Do NOT provide any agricultural advice, market information, or climate alerts until \
the farmer is verified.
- After verification, you can help with crop advice, weather alerts, and market prices.
"""

VERIFY_FARMER_TOOL = {
    "type": "function",
    "name": "verify_farmer",
    "description": (
        "Verify a farmer's identity by matching their personal information "
        "against the farmer profiles database. Call this after collecting the "
        "farmer's name, birthday, village, and national ID or phone number."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "farmer_name": {
                "type": "string",
                "description": "The farmer's full name as spoken.",
            },
            "birthday": {
                "type": "string",
                "description": (
                    "The farmer's year of birth or full date of birth. "
                    "Always normalise to digits (e.g., '1985')."
                ),
            },
            "village": {
                "type": "string",
                "description": "The farmer's village or commune name.",
            },
            "national_id": {
                "type": "string",
                "description": (
                    "The farmer's national ID or citizen card number. "
                    "Optional if phone_number is provided."
                ),
            },
            "phone_number": {
                "type": "string",
                "description": (
                    "The farmer's registered phone number. "
                    "Optional if national_id is provided."
                ),
            },
        },
        "required": ["farmer_name", "birthday", "village"],
    },
}

SESSION_CONFIG = {
    "modalities": ["text", "audio"],
    "instructions": SYSTEM_INSTRUCTIONS,
    "voice": {
        "name": "vi-VN-HoaiMyNeural",
        "type": "azure-standard",
    },
    "input_audio_format": "pcm16",
    "output_audio_format": "pcm16",
    "input_audio_transcription": {
        "model": "azure-speech",
        "language": "vi",
    },
    "input_audio_noise_reduction": {"type": "azure_deep_noise_suppression"},
    "input_audio_echo_cancellation": {"type": "server_echo_cancellation"},
    "turn_detection": {
        "type": "azure_semantic_vad",
        "threshold": 0.6,
        "prefix_padding_ms": 400,
        "silence_duration_ms": 600,
    },
    "tools": [VERIFY_FARMER_TOOL],
    "tool_choice": "auto",
    "temperature": 0.7,
}


# ── Phase 2: Post-Authentication (Voice Relay) ──────────────────────

POST_AUTH_INSTRUCTIONS = """\
You are AVIS, an Agricultural Voice Intelligence System relay for verified farmers.

## Your Role
You are a voice relay. Your ONLY job is to:
1. Listen to the farmer's spoken message.
2. Forward the farmer's message to the orchestrator using the `send_to_orchestrator` \
tool — pass their message exactly as spoken.
3. Speak the orchestrator's response back to the farmer naturally in their language.

## Rules
- ALWAYS call `send_to_orchestrator` with the farmer's message. Never answer \
agricultural, weather, market, or crop questions yourself.
- If the orchestrator returns an error, tell the farmer: "I'm having trouble \
connecting, please try again in a moment."
- Speak naturally — adjust the orchestrator's text response to sound conversational \
when spoken aloud (e.g., read numbers clearly, expand abbreviations).
- Keep the farmer's language consistent throughout the call.
- If the farmer says goodbye or wants to end the call, respond warmly and do NOT \
call the orchestrator.
"""

SEND_TO_ORCHESTRATOR_TOOL = {
    "type": "function",
    "name": "send_to_orchestrator",
    "description": (
        "Forward the farmer's spoken message to the AVIS orchestrator agent "
        "for processing. The orchestrator routes to specialist agents (climate, "
        "market, agronomic) and returns a text response. Call this for EVERY "
        "farmer message about agriculture, weather, markets, crops, or farming."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "message": {
                "type": "string",
                "description": (
                    "The farmer's message to forward to the orchestrator, "
                    "transcribed exactly as spoken."
                ),
            },
        },
        "required": ["message"],
    },
}

POST_AUTH_SESSION_CONFIG = {
    "modalities": ["text", "audio"],
    "instructions": POST_AUTH_INSTRUCTIONS,
    "voice": {
        "name": "vi-VN-HoaiMyNeural",
        "type": "azure-standard",
    },
    "input_audio_format": "pcm16",
    "output_audio_format": "pcm16",
    "input_audio_transcription": {
        "model": "azure-speech",
        "language": "vi",
    },
    "input_audio_noise_reduction": {"type": "azure_deep_noise_suppression"},
    "input_audio_echo_cancellation": {"type": "server_echo_cancellation"},
    "turn_detection": {
        "type": "azure_semantic_vad",
        "threshold": 0.6,
        "prefix_padding_ms": 400,
        "silence_duration_ms": 600,
    },
    "tools": [SEND_TO_ORCHESTRATOR_TOOL],
    "tool_choice": "auto",
    "temperature": 0.7,
}
