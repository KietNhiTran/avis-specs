# AVIS Unified Data Generator

Seed data generator for all 8 AVIS Cosmos DB containers. Produces realistic Vietnamese Mekong Delta agricultural data using ISO standards (ISO 3166-2 region codes, FAO crop codes, ISO 8601 timestamps).

## Prerequisites

- Python ≥ 3.11
- `COSMOS_ENDPOINT` environment variable (e.g. `https://zd-cosmos-avis-dev-sea.documents.azure.com:443/`)
- Azure CLI logged in with `Cosmos DB Built-in Data Contributor` role
- `avis-shared` package installed (sibling in monorepo)

## Installation

```bash
cd src/data-generator
pip install -e ".[dev]"
```

## Usage

```bash
# Seed all containers
avis-seed

# Dry run — generate without writing to Cosmos DB
avis-seed --dry-run

# Seed a single container
avis-seed --container weather-observations

# Clear existing data before seeding
avis-seed --clear

# Export seed data as JSON to data/seed/
avis-seed --export

# Verbose logging
avis-seed --verbose

# Combine flags
avis-seed --dry-run --export --verbose
```

## Containers Seeded

| Container | Count | Partition Key | Notes |
|-----------|-------|--------------|-------|
| `farmer-profiles` | 10 | `/farmerId` | Vietnamese farmers across 5 Mekong Delta regions |
| `buyer-profiles` | 5 | `/buyerId` | Mill, exporter, wholesaler, cooperative types |
| `weather-observations` | 450 | `/regionId` | 90 days × 5 regions with scenario-driven extremes |
| `market-prices` | 900 | `/regionId` | 60 days × 3 varieties × 5 regions |
| `agent-registry` | 4 | `/agentId` | Orchestrator, Climate, Market, Agronomic (planned) |
| `conversations` | 3 | `/farmerId` | Multi-turn with agent-source attribution |
| `matching-records` | 3 | `/matchId` | Consent-granted and consent-requested states |
| `alert-records` | 4 | `/regionId` | All 4 severity levels (Low → Critical) |

## Region ID Standard

Format: `{ISO 3166-1}-{ISO 3166-2 subdivision}-{district-slug}`

| `regionId` | Province | District | Weather Scenario |
|------------|----------|----------|-----------------|
| `VN-CT-codo` | Cần Thơ | Cờ Đỏ | Heat stress |
| `VN-CT-thotnot` | Cần Thơ | Thốt Nốt | Pest/disease |
| `VN-AG-chaudoc` | An Giang | Châu Đốc | Flood risk |
| `VN-DT-caolanh` | Đồng Tháp | Cao Lãnh | Drought |
| `VN-BT-binhdai` | Bến Tre | Bình Đại | Normal baseline |

### Adding New Regions

Add entries to `data_generator/reference_data/regions.py`:

```python
Region(
    region_id="TH-10-bangrak",
    country_code="TH",
    province_code="10",
    province_name="Bangkok",
    district_slug="bangrak",
    district_name="Bang Rak",
    center_lon=100.52,
    center_lat=13.73,
    weather_scenario="normal",
)
```

## Configuration

| Environment Variable | Default | Description |
|---------------------|---------|-------------|
| `COSMOS_ENDPOINT` | *(required)* | Cosmos DB account endpoint |
| `COSMOS_DATABASE` | `avis-db` | Database name |

## Testing

```bash
cd src/data-generator
pytest tests/ -v
```

## Project Structure

```
src/data-generator/
├── pyproject.toml
├── README.md
├── data_generator/
│   ├── __init__.py
│   ├── cli.py                       # CLI entrypoint
│   ├── cosmos_client.py             # Shared Cosmos upsert/clear module
│   ├── generators/
│   │   ├── __init__.py
│   │   ├── farmer_profiles.py
│   │   ├── buyer_profiles.py
│   │   ├── weather_observations.py
│   │   ├── market_prices.py
│   │   ├── agent_registry.py
│   │   ├── conversations.py
│   │   ├── matching_records.py
│   │   └── alert_records.py
│   └── reference_data/
│       ├── __init__.py
│       ├── regions.py               # ISO 3166-2 region definitions
│       └── varieties.py             # Rice variety codes + price ranges
└── tests/
    ├── conftest.py
    └── test_generators.py           # 47 unit tests
```
