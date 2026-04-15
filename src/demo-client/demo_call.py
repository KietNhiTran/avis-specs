"""AVIS Voice Live demo client — WebSocket-based Realtime Audio API.

Connects to Azure AI Foundry Realtime API, sends microphone audio,
handles verify_farmer function calls locally against Cosmos DB,
and plays back synthesised speech.

Usage:
    pip install websockets pyaudio azure-cosmos azure-identity
    export AZURE_AI_ENDPOINT=https://zd-ais-avis-dev-sea.services.ai.azure.com
    export COSMOS_ENDPOINT=https://zd-cosmos-avis-dev-sea.documents.azure.com:443/
    python demo_call.py

Requires:
    - Azure CLI login (az login) with appropriate RBAC roles
    - Microphone + speaker hardware
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
import struct
import sys
from pathlib import Path

import pyaudio
import websockets
from azure.cosmos import CosmosClient
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

# Allow importing from src/shared when run from repo root
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))

from avis_shared.models.farmer_profile import FarmerProfile  # noqa: E402
from avis_shared.verification.normalization import normalize_vietnamese_number  # noqa: E402
from avis_shared.verification.verify_farmer import verify_farmer  # noqa: E402
from voice_live_config import SESSION_CONFIG  # noqa: E402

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
DEPLOYMENT = os.environ.get("DEPLOYMENT_NAME", "gpt-4.1")
API_VERSION = "2025-04-01-preview"

# ── Audio settings (PCM 16-bit, 24 kHz mono — Realtime API default) ─
SAMPLE_RATE = 24_000
CHANNELS = 1
SAMPLE_WIDTH = 2  # bytes — 16-bit
CHUNK_FRAMES = 2400  # 100 ms @ 24 kHz
CHUNK_BYTES = CHUNK_FRAMES * CHANNELS * SAMPLE_WIDTH

DATABASE_NAME = "avis-db"
CONTAINER_NAME = "farmer-profiles"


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

    return json.dumps(
        {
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
    )


# ── WebSocket event handlers ────────────────────────────────────────

TOOL_HANDLERS = {
    "verify_farmer": _handle_verify_farmer,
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
    # Ask the model to continue generating a response
    await ws.send(json.dumps({"type": "response.create"}))
    logger.info("Returned function output and requested continuation")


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
        f"/openai/realtime"
        f"?api-version={API_VERSION}"
        f"&deployment={DEPLOYMENT}"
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
