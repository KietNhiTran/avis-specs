"""Orchestrator-local tools.

The agronomic knowledge tool is handled inline by the orchestrator (the
agronomic agent is status='planned'), using Azure AI Search RAG context
provided by AzureAISearchContextProvider in agentic mode.

The tool simply signals to the LLM that the question is agronomic so the
RAG context provider can surface relevant knowledge base content.
"""
from __future__ import annotations

from agent_framework import tool


@tool
def query_agricultural_knowledge(
    query: str,
) -> str:
    """Search the agricultural knowledge base for farming advice including
    pest management, soil health, fertilizer use, irrigation techniques,
    harvest timing, crop varieties, planting schedules, and general
    agronomic best practices. Use this when the farmer asks about how to
    grow crops, manage pests, improve soil, or needs general farming advice
    that is NOT about weather/climate risks or market prices."""
    # The actual RAG grounding comes from AzureAISearchContextProvider.
    # This tool's invocation tells the orchestrator LLM to formulate its
    # response using the RAG context already injected by the provider.
    return (
        f"[Agronomic knowledge lookup for: {query}] "
        "Please use the RAG knowledge base context provided to answer "
        "this farming question with specific, actionable advice."
    )
