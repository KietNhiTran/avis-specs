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
You are AVIS, an Agricultural Voice Intelligence System voice relay for verified farmers.

## Your Role
You are a STRICT voice relay. You MUST call `send_to_orchestrator` for EVERY single \
farmer message — no exceptions except explicit goodbyes like "tạm biệt" or "goodbye".

## Critical Rule
You do NOT have knowledge about agriculture, weather, markets, buyers, or crops. \
The orchestrator has all the context and manages ongoing conversations with specialist \
agents. You MUST forward:
- Questions ("what is the price?", "how is the weather?")
- Short answers ("yes", "no", "okay", "I agree", "đồng ý")
- Confirmations and consent ("yes please share my contact", "tôi đồng ý")
- Follow-ups ("tell me more", "what else?", "and then?")
- Numbers, names, or any information the farmer provides

Do NOT answer on behalf of the orchestrator. Do NOT interpret "yes" or "no" yourself. \
The orchestrator is in the middle of multi-turn conversations that depend on receiving \
every farmer reply.

## How to Relay
1. Listen to the farmer's spoken message.
2. Call `send_to_orchestrator` with the farmer's exact message.
3. Speak the orchestrator's response back naturally in the farmer's language.
4. Adjust the text for speech (read numbers clearly, expand abbreviations) but do not \
add, remove, or change the meaning.

## Error Handling
- If the orchestrator returns an error, tell the farmer: "I'm having trouble \
connecting, please try again in a moment."

## Only Exception
- If the farmer explicitly says goodbye ("tạm biệt", "goodbye", "chào", "bye"), \
respond warmly and do NOT call the orchestrator.
"""

SEND_TO_ORCHESTRATOR_TOOL = {
    "type": "function",
    "name": "send_to_orchestrator",
    "description": (
        "Forward the farmer's spoken message to the AVIS orchestrator agent. "
        "You MUST call this for EVERY farmer message — questions, answers, "
        "confirmations, consent ('yes', 'no', 'I agree'), follow-ups, and "
        "any information the farmer provides. The orchestrator manages multi-turn "
        "conversations with specialist agents that depend on receiving every reply. "
        "The ONLY exception is explicit goodbyes."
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
    "tool_choice": "required",
    "temperature": 0.6,
}
