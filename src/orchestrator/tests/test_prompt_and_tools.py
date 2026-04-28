"""Unit tests for the orchestrator system prompt and tools."""
from __future__ import annotations


from orchestrator_agent.prompts.system_prompt import SYSTEM_PROMPT
from orchestrator_agent.tools import query_agricultural_knowledge


class TestSystemPrompt:
    """Test system prompt content."""

    def test_prompt_contains_tool_names(self):
        """System prompt references all three tool names."""
        assert "assess_climate_risk" in SYSTEM_PROMPT
        assert "match_market_buyer" in SYSTEM_PROMPT
        assert "query_agricultural_knowledge" in SYSTEM_PROMPT

    def test_prompt_contains_language_instruction(self):
        """System prompt instructs to respond in farmer's language."""
        assert "same language" in SYSTEM_PROMPT

    def test_prompt_contains_role(self):
        """System prompt defines the orchestrator role."""
        assert "AVIS Orchestrator" in SYSTEM_PROMPT


class TestAgronomicTool:
    """Test the local agronomic knowledge tool."""

    def test_query_returns_string(self):
        """Tool returns a string response."""
        result = query_agricultural_knowledge(query="How to manage brown planthopper?")
        assert isinstance(result, str)
        assert "brown planthopper" in result.lower() or "knowledge lookup" in result.lower()
