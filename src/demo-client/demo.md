# AVIS Voice Live Demo

## Prerequisites

1. **Azure CLI login** with RBAC roles on Cosmos DB + AI Foundry:
   ```powershell
   az login
   ```

2. **Seed Cosmos DB** with test farmer profiles:
   ```powershell
   cd src/shared
   pip install -e .
   $env:COSMOS_ENDPOINT = "https://zd-cosmos-avis-dev-sea.documents.azure.com:443/"
   python -m avis_shared.seed_farmer_profiles
   ```

3. **Install demo client dependencies**:
   ```powershell
   pip install websockets pyaudio httpx
   ```

4. **Start the agent stack** (for post-auth relay):
   ```powershell
   # Terminal 1 — Climate Agent (port 8000)
   cd src/climate
   uvicorn climate_agent.app:app --host 0.0.0.0 --port 8000 --reload

   # Terminal 2 — Market Agent (port 8001)
   cd src/market
   uvicorn market_agent.app:app --host 0.0.0.0 --port 8001 --reload

   # Terminal 3 — Orchestrator (port 8002)
   cd src/orchestrator
   uvicorn orchestrator_agent.app:app --host 0.0.0.0 --port 8002 --reload
   ```

## Run the demo

```powershell
cd src/demo-client
$env:AZURE_AI_ENDPOINT = "https://zd-ais-avis-dev-sea.services.ai.azure.com"
$env:COSMOS_ENDPOINT = "https://zd-cosmos-avis-dev-sea.documents.azure.com:443/"
python demo_call.py
```

## Demo scenario (speak in Vietnamese)

Use seed farmer **Nguyễn Văn Minh**:

| Step | AVIS asks | You say |
|------|-----------|---------|
| 1 | Greeting + asks name | "Tôi là Nguyễn Văn Minh" |
| 2 | Asks birthday | "Một chín tám năm" (or "1985") |
| 3 | Asks village | "Đông Thắng" |
| 4 | Asks ID or phone | "không chín không một hai ba bốn năm sáu bảy" |
| 5 | ✅ Verified — offers help | Ask about rice prices, weather, etc. |

### Post-authentication (orchestrator relay)

After verification succeeds, the Voice Live session automatically swaps to **relay mode** — your speech is transcribed, forwarded to the orchestrator agent, and the response is spoken back.

| Step | You say | What happens |
|------|---------|--------------|
| 6 | "Thời tiết tuần này có ảnh hưởng gì đến lúa không?" | → Orchestrator → Climate Agent → spoken response |
| 7 | "Vậy tôi nên làm gì?" | → Follow-up via same session (multi-turn) |
| 8 | "Giá gạo ST25 hôm nay bao nhiêu?" | → Orchestrator → Market Agent → spoken response |
| 9 | "Tạm biệt" | AVIS says goodbye (no orchestrator call) |

> **Note:** The orchestrator must be running at `http://localhost:8002` (default).
> Set `$env:ORCHESTRATOR_URL` to override.

To demo a **failed** verification, give wrong answers (e.g., wrong village "Hà Nội") — AVIS will say verification failed and suggest contacting the cooperative.

## Other test farmers

- **Trần Thị Lan** — birthday 1978, village Thới Hưng, phone 0902345678
- **Lê Văn Hùng** — birthday 1990, village Trung An, phone 0903456789 (no national ID)

## Notes

- Requires a **microphone + speaker** — the demo streams real audio over WebSocket
- Press **Ctrl+C** to end the session
- Post-verification, GPT-4.1 continues the conversation as an agricultural advisor (but no real agent tools are wired yet — that's the orchestrator phase)
