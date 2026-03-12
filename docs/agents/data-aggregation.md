# Data Aggregation Agent

## Purpose
Collect, cleanse, normalize, and structure multi-source agricultural and market data so downstream agents can produce reliable, locally relevant insights.

## Primary Users
- Downstream agents (climate, agronomic, market, coordination, insurance/credit readiness)
- Orchestration layer

## Inputs
- Weather data (APIs)
- Satellite imagery-derived signals
- Commodity and market price feeds
- Soil data feeds (major crops)
- Local sensors (where available)
- Government advisories

## Outputs
- Normalized, structured datasets
- Data quality flags (missingness, anomalies, staleness)
- Localized feature sets for downstream agents

## Responsibilities
- Harmonize formats, units, and time windows
- Validate and flag low-quality inputs
