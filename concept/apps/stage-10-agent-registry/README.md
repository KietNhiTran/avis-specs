# AVIS Agent Registry

A2A agent cards and discovery service for the AVIS Asia platform. Provides CRUD operations for agent cards and a discovery endpoint for the Orchestrator to find agents by capability.

## Prerequisites

- Python 3.12+
- Azure CLI logged in (`az login`)
- Cosmos DB account with `agent-registry` container in `avis-db` database

## Local Development

```bash
# Copy environment config
cp .env.example .env
# Edit .env with your Cosmos DB endpoint

# Install dependencies
pip install -r requirements.txt

# Run the service
PYTHONPATH=src python -m uvicorn app.main:app --reload --port 8080