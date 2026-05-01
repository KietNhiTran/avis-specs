"""AVIS Voice Live demo client — WebSocket-based Voice Live API.

Two-phase voice pipeline:
  1. AUTH — Voice Live collects farmer identity, verify_farmer tool checks Cosmos DB
  2. RELAY — Voice Live transcribes speech, send_to_orchestrator tool forwards to
     the orchestrator REST API, response is spoken back via TTS

Usage:
    pip install websockets pyaudio azure-cosmos azure-identity httpx
    export AZURE_AI_ENDPOINT=https://zd-ais-avis-dev-sea.services.ai.azure.com
    export COSMOS_ENDPOINT=https://zd-cosmos-avis-dev-sea.documents.azure.com:443/
    python demo_call.py

Requires:
    - Azure CLI login (az login) with appropriate RBAC roles
    - Microphone + speaker hardware
    - Orchestrator agent running (default http://localhost:8002) for post-auth relay
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
import sys
import uuid
from dataclasses import dataclass, field
from pathlib import Path

import httpx
import pyaudio
import websockets
from azure.cosmos import CosmosClient
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

# Allow importing from src/shared when run from repo root
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))

from avis_shared.models.farmer_profile import FarmerProfile  # noqa: E402
from avis_shared.verification.verify_farmer import verify_farmer  # noqa: E402
from voice_live_config import POST_AUTH_SESSION_CONFIG, SESSION_CONFIG  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# ── Azure configuration ─────────────────────────────────────────────
AZURE_AI_ENDPOINT = os.environ.get(
    "AZURE_AI_ENDPOINT",
    "https://zd-ais-avis-dev-sea.services.ai.azure.com",
)
COSMOS_ENDPOINT = os.environ.get(
    "COSMOS_ENDPOINT",
    "https://zd-cosmos-avis-dev-sea.documents.azure.com:443/",
)
MODEL = os.environ.get("VOICE_LIVE_MODEL", "gpt-4.1")
API_VERSION = "2025-10-01"
ORCHESTRATOR_URL = os.environ.get(
    "ORCHESTRATOR_URL",
    "http://localhost:8002/api/v1/conversation",
)

# ── Audio settings (PCM 16-bit, 24 kHz mono — Realtime API default) ─
SAMPLE_RATE = 24_000
CHANNELS = 1
SAMPLE_WIDTH = 2  # bytes — 16-bit
CHUNK_FRAMES = 2400  # 100 ms @ 24 kHz
CHUNK_BYTES = CHUNK_FRAMES * CHANNELS * SAMPLE_WIDTH

DATABASE_NAME = "avis-db"
CONTAINER_NAME = "farmer-profiles"


@dataclass
class CallState:
    """Tracks call state across auth → relay phases."""

    authenticated: bool = False
    farmer_id: str = ""
    farmer_name: str = ""
    region_id: str = ""
    preferred_language: str = "vi"
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))


# Module-level call state — reset per run
_call_state = CallState()


# ── Cosmos DB helpers ────────────────────────────────────────────────

_credential = DefaultAzureCredential()
_cosmos_client: CosmosClient | None = None


def _get_cosmos_container():
    global _cosmos_client
    if _cosmos_client is None:
        _cosmos_client = CosmosClient(COSMOS_ENDPOINT, credential=_credential)
    database = _cosmos_client.get_database_client(DATABASE_NAME)
    return database.get_container_client(CONTAINER_NAME)


def _lookup_farmer_by_name(name: str) -> FarmerProfile | None:
    """Query Cosmos DB for a farmer by name (case-insensitive contains)."""
    container = _get_cosmos_container()
    query = (
        "SELECT * FROM c WHERE CONTAINS(LOWER(c.name), @name_lower, true)"
    )
    params = [{"name": "@name_lower", "value": name.lower()}]
    items = list(
        container.query_items(
            query=query,
            parameters=params,
            enable_cross_partition_query=True,
            max_item_count=1,
        )
    )
    if items:
        return FarmerProfile.model_validate(items[0])
    return None


def _handle_verify_farmer(arguments: dict) -> str:
    """Execute the verify_farmer tool call and return a JSON result string."""
    farmer_name = arguments.get("farmer_name", "")
    farmer = _lookup_farmer_by_name(farmer_name)

    if farmer is None:
        return json.dumps(
            {
                "verified": False,
                "reason": f"No farmer profile found matching name '{farmer_name}'.",
            }
        )

    result = verify_farmer(
        stored=farmer.personal_verification,
        farmer_id=farmer.farmer_id,
        birthday_answer=arguments.get("birthday"),
        village_answer=arguments.get("village"),
        national_id_answer=arguments.get("national_id"),
        phone_answer=arguments.get("phone_number"),
    )

    response = {
        "verified": result.authenticated,
        "farmer_id": result.farmer_id,
        "farmer_name": farmer.name,
        "preferred_language": farmer.language,
        "fields_matched": result.fields_matched_count,
        "match_details": [
            {
                "field": r.field_name,
                "matched": r.matched,
                "score": r.similarity_score or 0.0,
            }
            for r in result.match_results
        ],
    }

    # Populate call state on successful verification
    if result.authenticated:
        _call_state.authenticated = True
        _call_state.farmer_id = result.farmer_id or ""
        _call_state.farmer_name = farmer.name
        _call_state.region_id = getattr(farmer, "region_id", "")
        _call_state.preferred_language = farmer.language or "vi"
        logger.info(
            "Farmer authenticated: %s (%s) — session %s",
            farmer.name, result.farmer_id, _call_state.session_id,
        )

    return json.dumps(response)


# ── Orchestrator bridge ──────────────────────────────────────────

async def _handle_send_to_orchestrator(arguments: dict) -> str:
    """Forward farmer message to the orchestrator REST API and return response."""
    message = arguments.get("message", "")
    if not message:
        return json.dumps({"error": "Empty message"})

    payload = {
        "farmerId": _call_state.farmer_id,
        "message": message,
        "sessionId": _call_state.session_id,
    }
    logger.info(
        "→ Orchestrator: farmer=%s session=%s message=%s",
        _call_state.farmer_id, _call_state.session_id, message[:80],
    )

    try:
        # Use generous read timeout — orchestrator may take 30-90s for A2A routing
        timeout = httpx.Timeout(connect=5.0, read=120.0, write=5.0, pool=5.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(ORCHESTRATOR_URL, json=payload)
            resp.raise_for_status()
            data = resp.json()
            orchestrator_reply = data.get("message", "")
            logger.info("← Orchestrator: %s", orchestrator_reply[:120])
            return json.dumps({"response": orchestrator_reply})
    except httpx.HTTPStatusError as exc:
        logger.error("Orchestrator HTTP %s: %s", exc.response.status_code, exc.response.text[:200])
        return json.dumps({"error": f"Orchestrator returned {exc.response.status_code}"})
    except Exception as exc:
        logger.error("Orchestrator call failed: %s", exc)
        return json.dumps({"error": "Could not reach orchestrator"})


# ── WebSocket event handlers ────────────────────────────────────────

TOOL_HANDLERS = {
    "verify_farmer": _handle_verify_farmer,
    "send_to_orchestrator": _handle_send_to_orchestrator,
}


async def _send_session_update(ws):
    """Send session.update with tools and instructions."""
    event = {
        "type": "session.update",
        "session": SESSION_CONFIG,
    }
    await ws.send(json.dumps(event))
    logger.info("Sent session.update with verify_farmer tool")


async def _handle_function_call(ws, call_id: str, name: str, arguments_json: str):
    """Handle a function call from the model, execute locally, return result."""
    logger.info("Function call: %s (call_id=%s)", name, call_id)
    handler = TOOL_HANDLERS.get(name)
    if handler is None:
        output = json.dumps({"error": f"Unknown function: {name}"})
    else:
        try:
            arguments = json.loads(arguments_json)
            # send_to_orchestrator is async; verify_farmer is sync
            if asyncio.iscoroutinefunction(handler):
                output = await handler(arguments)
            else:
                output = handler(arguments)
        except Exception as exc:
            logger.exception("Error executing %s", name)
            output = json.dumps({"error": str(exc)})

    # Return function output to the conversation
    await ws.send(
        json.dumps(
            {
                "type": "conversation.item.create",
                "item": {
                    "type": "function_call_output",
                    "call_id": call_id,
                    "output": output,
                },
            }
        )
    )
    # If farmer just got verified, swap session to relay mode
    if name == "verify_farmer" and _call_state.authenticated:
        await _transition_to_relay(ws)

    # Ask the model to continue generating a response
    await ws.send(json.dumps({"type": "response.create"}))
    logger.info("Returned function output and requested continuation")


async def _transition_to_relay(ws):
    """Swap Voice Live session from auth phase to orchestrator relay phase."""
    event = {
        "type": "session.update",
        "session": POST_AUTH_SESSION_CONFIG,
    }
    await ws.send(json.dumps(event))
    logger.info(
        "Session transitioned to RELAY mode — farmer=%s session=%s",
        _call_state.farmer_id, _call_state.session_id,
    )


async def _stream_microphone(ws, stop_event: asyncio.Event):
    """Capture microphone audio and stream to the Realtime API."""
    pa = pyaudio.PyAudio()
    stream = pa.open(
        format=pyaudio.paInt16,
        channels=CHANNELS,
        rate=SAMPLE_RATE,
        input=True,
        frames_per_buffer=CHUNK_FRAMES,
    )
    logger.info("Microphone streaming started (Ctrl+C to stop)")
    try:
        while not stop_event.is_set():
            data = await asyncio.to_thread(stream.read, CHUNK_FRAMES, exception_on_overflow=False)
            encoded = base64.b64encode(data).decode("ascii")
            await ws.send(
                json.dumps(
                    {
                        "type": "input_audio_buffer.append",
                        "audio": encoded,
                    }
                )
            )
    finally:
        stream.stop_stream()
        stream.close()
        pa.terminate()


async def _receive_events(ws, audio_stream, stop_event: asyncio.Event):
    """Process server events: audio playback, transcripts, function calls."""
    try:
        async for raw_msg in ws:
            event = json.loads(raw_msg)
            event_type = event.get("type", "")

            if event_type == "session.created":
                logger.info("Session created: %s", event.get("session", {}).get("id"))

            elif event_type == "session.updated":
                logger.info("Session updated successfully")

            elif event_type == "response.audio.delta":
                # Decode and play audio
                audio_bytes = base64.b64decode(event["delta"])
                audio_stream.write(audio_bytes)

            elif event_type == "response.audio_transcript.delta":
                # Print partial transcript of model's speech
                print(event.get("delta", ""), end="", flush=True)

            elif event_type == "response.audio_transcript.done":
                # Newline after complete utterance
                print()

            elif event_type == "input_audio_buffer.speech_started":
                logger.debug("User speech detected")

            elif event_type == "input_audio_buffer.speech_stopped":
                logger.debug("User speech ended")

            elif event_type == "conversation.item.input_audio_transcription.completed":
                transcript = event.get("transcript", "")
                if transcript:
                    logger.info("User said: %s", transcript.strip())

            elif event_type == "response.function_call_arguments.done":
                await _handle_function_call(
                    ws,
                    call_id=event["call_id"],
                    name=event["name"],
                    arguments_json=event["arguments"],
                )

            elif event_type == "error":
                logger.error("Server error: %s", event.get("error", {}))

            elif event_type == "response.done":
                logger.debug("Response complete")

            else:
                logger.debug("Event: %s", event_type)

    except websockets.exceptions.ConnectionClosed:
        logger.info("Connection closed")
    finally:
        stop_event.set()


async def main():
    """Connect to Realtime API and run the voice authentication demo."""
    # Obtain a bearer token for the Azure AI endpoint
    token_provider = get_bearer_token_provider(
        _credential,
        "https://cognitiveservices.azure.com/.default",
    )
    token = token_provider()

    ws_url = (
        f"{AZURE_AI_ENDPOINT.replace('https://', 'wss://')}"
        f"/voice-live/realtime"
        f"?api-version={API_VERSION}"
        f"&model={MODEL}"
    )

    logger.info("Connecting to %s", ws_url)

    # Set up audio output
    pa = pyaudio.PyAudio()
    output_stream = pa.open(
        format=pyaudio.paInt16,
        channels=CHANNELS,
        rate=SAMPLE_RATE,
        output=True,
        frames_per_buffer=CHUNK_FRAMES,
    )

    stop_event = asyncio.Event()

    try:
        async with websockets.connect(
            ws_url,
            additional_headers={
                "Authorization": f"Bearer {token}",
            },
            max_size=2**24,  # 16 MB — audio frames can be large
            ping_interval=30,  # send pings every 30s
            ping_timeout=120,  # allow 120s before timeout (orchestrator can be slow)
        ) as ws:
            # Configure session with tools and instructions
            await _send_session_update(ws)

            # Run microphone input and event processing concurrently
            await asyncio.gather(
                _stream_microphone(ws, stop_event),
                _receive_events(ws, output_stream, stop_event),
            )
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    finally:
        output_stream.stop_stream()
        output_stream.close()
        pa.terminate()


if __name__ == "__main__":
    asyncio.run(main())
