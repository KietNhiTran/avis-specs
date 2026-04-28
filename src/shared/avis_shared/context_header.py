"""Machine-parseable context header for A2A inter-agent communication.

The orchestrator prepends a structured header to every A2A message.
Specialist agents parse this header in code (not LLM) to extract
farmer_id, region_id, and other context reliably.

Format:
    ---AVIS_CONTEXT---
    farmer_id=farmer-001-minh
    region_id=VN-CT-codo
    farmer_name=Nguyễn Văn Minh
    crops=IR 50404 (dough, 0.6 ha) | OM 18 (seedling, 0.6 ha)
    ---END_AVIS_CONTEXT---

    <actual message here>
"""
from __future__ import annotations

import contextvars
from dataclasses import dataclass, field

HEADER_START = "---AVIS_CONTEXT---"
HEADER_END = "---END_AVIS_CONTEXT---"


@dataclass
class FarmerContext:
    """Structured farmer context extracted from A2A messages."""

    farmer_id: str = ""
    region_id: str = ""
    farmer_name: str = ""
    crops: str = ""
    extra: dict[str, str] = field(default_factory=dict)


# ContextVar for specialist agents — set by parse_context_header()
agent_farmer_context: contextvars.ContextVar[FarmerContext] = contextvars.ContextVar(
    "agent_farmer_context", default=FarmerContext()
)


def build_context_header(
    farmer_id: str,
    region_id: str,
    farmer_name: str = "",
    crops: str = "",
    **extra: str,
) -> str:
    """Build a machine-parseable context header string."""
    lines = [HEADER_START]
    lines.append(f"farmer_id={farmer_id}")
    lines.append(f"region_id={region_id}")
    if farmer_name:
        lines.append(f"farmer_name={farmer_name}")
    if crops:
        lines.append(f"crops={crops}")
    for key, value in extra.items():
        lines.append(f"{key}={value}")
    lines.append(HEADER_END)
    return "\n".join(lines)


def parse_context_header(message: str) -> tuple[FarmerContext, str]:
    """Parse and strip the context header from an A2A message.

    Returns (FarmerContext, remaining_message). If no header is found,
    returns (empty FarmerContext, original message).
    """
    if HEADER_START not in message:
        return FarmerContext(), message

    start_idx = message.index(HEADER_START)
    end_marker_idx = message.find(HEADER_END)
    if end_marker_idx == -1:
        return FarmerContext(), message

    header_block = message[start_idx + len(HEADER_START):end_marker_idx].strip()
    remaining = message[end_marker_idx + len(HEADER_END):].strip()

    ctx = FarmerContext()
    for line in header_block.split("\n"):
        line = line.strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if key == "farmer_id":
            ctx.farmer_id = value
        elif key == "region_id":
            ctx.region_id = value
        elif key == "farmer_name":
            ctx.farmer_name = value
        elif key == "crops":
            ctx.crops = value
        else:
            ctx.extra[key] = value

    return ctx, remaining
