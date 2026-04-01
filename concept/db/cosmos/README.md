# Stage 8: Cosmos DB Schema

Creates the `avis-db` database and all 6 containers in the Cosmos DB account
provisioned in Stage 2.

## Containers

| Container | Partition Key | TTL | Purpose |
|-----------|--------------|-----|---------|
| `farmer-profiles` | `/farmerId` | None | Farmer demographics, farm details, voiceprint refs |
| `buyer-profiles` | `/buyerId` | None | Buyer business info, preferences, consent status |
| `conversations` | `/farmerId` | 30 days | Voice conversation sessions with continuation |
| `matching-records` | `/farmerId` | 30 days | Buyer-seller matching results, consent audit |
| `alert-records` | `/regionId` | 90 days | Climate alerts with severity and review status |
| `agent-registry` | `/agentId` | None | A2A agent cards for discovery |

## Authentication

Uses `DefaultAzureCredential` — managed identity in Azure, `az login` locally.
The user-assigned managed identity `zd-id-avis-dev-ase` must have the
`Cosmos DB Built-in Data Contributor` role on the account (assigned in Stage 2).

## Run Locally

```bash
az login
export COSMOS_ENDPOINT="https://zd-cosmos-avis-dev-ase.documents.azure.com:443/"
export COSMOS_DATABASE="avis-db"
pip install -r requirements.txt
python main.py