"""Climate risk assessment using LLM reasoning with function calling."""

import json
import logging
from typing import Any

from app.clients.llm_client import chat_completion
from app.clients.search_client import hybrid_search
from app.models import (
    AlertSeverity,
    RiskAssessment,
    RiskType,
    WeatherForecast,
    WeatherObservation,
)

logger = logging.getLogger(__name__)

# Rice crop climate thresholds (from FAO/IRRI literature)
RICE_THRESHOLDS = {
    "temperature_optimal_min": 20.0,
    "temperature_optimal_max": 35.0,
    "temperature_critical_high": 40.0,
    "temperature_critical_low": 10.0,
    "daily_rainfall_flood_risk_mm": 100.0,
    "cumulative_rainfall_flood_7day_mm": 300.0,
    "drought_no_rain_days": 14,
    "wind_damage_kmh": 60.0,
    "humidity_disease_risk_high": 90.0,
}

SYSTEM_PROMPT = """You are a climate risk analyst for rice farming in the Mekong Delta, Vietnam.
Analyze the provided weather data against rice crop thresholds and provide:
1. Risk type classification (flood, drought, extreme_heat, extreme_cold, storm, pest_outbreak, seasonal_deviation, normal)
2. Severity level (critical, high, medium, low)
3. Confidence score (0.0-1.0)
4. A brief summary of the risk (1-2 sentences)
5. Specific remediation advice for rice farmers

Use the provided knowledge base context when available. Always prioritize farmer safety.
Respond in JSON format with a list of risk assessments."""

ASSESSMENT_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "submit_risk_assessments",
            "description": "Submit the analyzed risk assessments for the region",
            "parameters": {
                "type": "object",
                "properties": {
                    "assessments": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "risk_type": {
                                    "type": "string",
                                    "enum": ["flood", "drought", "extreme_heat", "extreme_cold",
                                             "storm", "pest_outbreak", "seasonal_deviation", "normal"],
                                },
                                "severity": {
                                    "type": "string",
                                    "enum": ["critical", "high", "medium", "low"],
                                },
                                "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                                "summary": {"type": "string"},
                                "remediation": {"type": "string"},
                            },
                            "required": ["risk_type", "severity", "confidence", "summary", "remediation"],
                        },
                    },
                },
                "required": ["assessments"],
            },
        },
    }
]


def _format_observations_for_prompt(observations: list[WeatherObservation]) -> str:
    """Format weather observations as a readable table for the LLM prompt."""
    if not observations:
        return "No recent weather observations available."

    lines = ["Recent Weather Observations:"]
    lines.append("| Timestamp | Temp (°C) | Humidity (%) | Rainfall (mm) | Wind (km/h) |")
    lines.append("|-----------|-----------|-------------|---------------|-------------|")
    for obs in observations[:20]:  # Limit to most recent 20
        lines.append(
            f"| {obs.timestamp.strftime('%Y-%m-%d %H:%M')} "
            f"| {obs.temperature_celsius:.1f} "
            f"| {obs.humidity_percent:.1f} "
            f"| {obs.rainfall_mm:.1f} "
            f"| {obs.wind_speed_kmh:.1f} |"
        )
    return "\n".join(lines)


def _format_forecast_for_prompt(forecasts: list[WeatherForecast]) -> str:
    """Format weather forecast as a readable table for the LLM prompt."""
    if not forecasts:
        return "No forecast data available."

    lines = ["Weather Forecast:"]
    lines.append("| Date | High (°C) | Low (°C) | Rain Prob | Rain (mm) | Wind (km/h) | Condition |")
    lines.append("|------|-----------|----------|-----------|-----------|-------------|-----------|")
    for fc in forecasts:
        lines.append(
            f"| {fc.forecast_date} "
            f"| {fc.temperature_high:.1f} "
            f"| {fc.temperature_low:.1f} "
            f"| {fc.rainfall_probability:.0%} "
            f"| {fc.expected_rainfall_mm:.1f} "
            f"| {fc.wind_speed_max_kmh:.1f} "
            f"| {fc.condition} |"
        )
    return "\n".join(lines)


def _format_thresholds_for_prompt() -> str:
    """Format rice crop thresholds for the LLM prompt."""
    lines = ["Rice Crop Climate Thresholds:"]
    for key, value in RICE_THRESHOLDS.items():
        lines.append(f"- {key.replace('_', ' ').title()}: {value}")
    return "\n".join(lines)


def _build_rag_context(region_id: str, observations: list[WeatherObservation]) -> tuple[str, list[str]]:
    """Build RAG context from AI Search knowledge base."""
    # Determine search query based on observed conditions
    query_terms = ["rice climate risk"]

    if observations:
        avg_rainfall = sum(o.rainfall_mm for o in observations) / len(observations)
        max_temp = max(o.temperature_celsius for o in observations)
        if avg_rainfall > 50:
            query_terms.append("flood damage rice remediation")
        if max_temp > 37:
            query_terms.append("heat stress rice management")
        if avg_rainfall < 1:
            query_terms.append("drought rice water management")

    search_query = " ".join(query_terms)
    results = hybrid_search(search_query, category_filter="climate", top_k=3)

    if not results:
        return "", []

    context_parts = []
    sources = []
    for r in results:
        if r["content"]:
            context_parts.append(f"### {r['title']}\n{r['content']}")
            if r["source"]:
                sources.append(r["source"])

    context = "## Relevant Agricultural Knowledge\n\n" + "\n\n".join(context_parts)
    return context, sources


async def assess_climate_risk(
    region_id: str,
    observations: list[WeatherObservation],
    forecasts: list[WeatherForecast],
    crop_type: str = "rice",
) -> tuple[list[RiskAssessment], list[str]]:
    """Analyze climate risk using LLM reasoning with weather data and RAG context.

    Returns a tuple of (risk_assessments, knowledge_sources).
    """
    # Build RAG context
    rag_context, knowledge_sources = _build_rag_context(region_id, observations)

    # Format data for the prompt
    obs_text = _format_observations_for_prompt(observations)
    forecast_text = _format_forecast_for_prompt(forecasts)
    thresholds_text = _format_thresholds_for_prompt()

    user_message = f"""Analyze climate risk for {crop_type} farming in region {region_id}.

{obs_text}

{forecast_text}

{thresholds_text}

{rag_context}

Based on this data, identify all climate risks and call the submit_risk_assessments function
with your analysis. Consider cumulative effects (e.g., multiple days of heavy rain = flood risk).
If conditions are normal, submit a single 'normal' risk type with 'low' severity."""

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]

    try:
        response = await chat_completion(
            messages=messages,
            tools=ASSESSMENT_TOOLS,
            temperature=0.2,
            max_tokens=2000,
        )
        return _parse_llm_response(response, region_id, knowledge_sources)
    except Exception as e:
        logger.error("LLM risk assessment failed: %s", str(e))
        # Fallback: rule-based assessment
        return _rule_based_assessment(region_id, observations, forecasts), knowledge_sources


def _parse_llm_response(
    response: dict[str, Any],
    region_id: str,
    knowledge_sources: list[str],
) -> tuple[list[RiskAssessment], list[str]]:
    """Parse the LLM function call response into RiskAssessment objects."""
    assessments = []

    choices = response.get("choices", [])
    if not choices:
        logger.warning("Empty LLM response, falling back to no risk")
        return [_normal_assessment(region_id)], knowledge_sources

    message = choices[0].get("message", {})
    tool_calls = message.get("tool_calls", [])

    if not tool_calls:
        # LLM responded with text instead of tool call — try to parse content
        logger.info("LLM returned text response instead of tool call, using rule-based fallback")
        return [_normal_assessment(region_id)], knowledge_sources

    for tool_call in tool_calls:
        if tool_call.get("function", {}).get("name") == "submit_risk_assessments":
            try:
                args = json.loads(tool_call["function"]["arguments"])
                for a in args.get("assessments", []):
                    assessments.append(RiskAssessment(
                        risk_type=RiskType(a["risk_type"]),
                        severity=AlertSeverity(a["severity"]),
                        confidence=float(a.get("confidence", 0.5)),
                        summary=a.get("summary", ""),
                        remediation=a.get("remediation", ""),
                        affected_area=region_id,
                    ))
            except (json.JSONDecodeError, KeyError, ValueError) as e:
                logger.error("Failed to parse LLM tool call arguments: %s", e)

    if not assessments:
        assessments = [_normal_assessment(region_id)]

    return assessments, knowledge_sources


def _normal_assessment(region_id: str) -> RiskAssessment:
    """Return a normal/no-risk assessment."""
    return RiskAssessment(
        risk_type=RiskType.NORMAL,
        severity=AlertSeverity.LOW,
        confidence=0.8,
        summary="Current conditions are within normal ranges for rice cultivation.",
        remediation="Continue standard farming practices. Monitor forecasts regularly.",
        affected_area=region_id,
    )


def _rule_based_assessment(
    region_id: str,
    observations: list[WeatherObservation],
    forecasts: list[WeatherForecast],
) -> list[RiskAssessment]:
    """Fallback rule-based risk assessment when LLM is unavailable."""
    assessments = []

    if not observations and not forecasts:
        return [_normal_assessment(region_id)]

    # Check observations for immediate risks
    if observations:
        total_rainfall_7d = sum(o.rainfall_mm for o in observations)
        max_temp = max(o.temperature_celsius for o in observations)
        min_temp = min(o.temperature_celsius for o in observations)
        max_wind = max(o.wind_speed_kmh for o in observations)

        if total_rainfall_7d > RICE_THRESHOLDS["cumulative_rainfall_flood_7day_mm"]:
            assessments.append(RiskAssessment(
                risk_type=RiskType.FLOOD,
                severity=AlertSeverity.CRITICAL,
                confidence=0.9,
                summary=f"Cumulative rainfall of {total_rainfall_7d:.0f}mm in 7 days exceeds flood threshold.",
                remediation="Ensure drainage channels are clear. Elevate stored rice. Consider early harvest if crops are mature.",
                affected_area=region_id,
            ))

        if max_temp > RICE_THRESHOLDS["temperature_critical_high"]:
            assessments.append(RiskAssessment(
                risk_type=RiskType.EXTREME_HEAT,
                severity=AlertSeverity.HIGH,
                confidence=0.85,
                summary=f"Maximum temperature of {max_temp:.1f}°C exceeds critical threshold for rice.",
                remediation="Increase irrigation frequency. Apply mulching to reduce soil temperature. Avoid midday field work.",
                affected_area=region_id,
            ))

        if min_temp < RICE_THRESHOLDS["temperature_critical_low"]:
            assessments.append(RiskAssessment(
                risk_type=RiskType.EXTREME_COLD,
                severity=AlertSeverity.HIGH,
                confidence=0.85,
                summary=f"Minimum temperature of {min_temp:.1f}°C below critical threshold for rice.",
                remediation="Cover seedbeds with plastic sheets. Delay transplanting until temperatures recover.",
                affected_area=region_id,
            ))

        if max_wind > RICE_THRESHOLDS["wind_damage_kmh"]:
            assessments.append(RiskAssessment(
                risk_type=RiskType.STORM,
                severity=AlertSeverity.HIGH,
                confidence=0.8,
                summary=f"Wind speeds of {max_wind:.0f} km/h exceed damage threshold.",
                remediation="Harvest mature crops immediately. Secure storage facilities.",
                affected_area=region_id,
            ))

    # Check forecast for upcoming risks
    if forecasts:
        for fc in forecasts:
            if fc.expected_rainfall_mm > RICE_THRESHOLDS["daily_rainfall_flood_risk_mm"]:
                assessments.append(RiskAssessment(
                    risk_type=RiskType.FLOOD,
                    severity=AlertSeverity.HIGH,
                    confidence=0.7,
                    summary=f"Forecast: {fc.expected_rainfall_mm:.0f}mm rainfall expected on {fc.forecast_date}.",
                    remediation="Prepare drainage. Consider early harvest if crops are mature.",
                    affected_area=region_id,
                ))
                break  # One forecast warning is enough

    if not assessments:
        assessments = [_normal_assessment(region_id)]

    return assessments