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
   pip install websockets pyaudio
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

To demo a **failed** verification, give wrong answers (e.g., wrong village "Hà Nội") — AVIS will say verification failed and suggest contacting the cooperative.

## Other test farmers

- **Trần Thị Lan** — birthday 1978, village Thới Hưng, phone 0902345678
- **Lê Văn Hùng** — birthday 1990, village Trung An, phone 0903456789 (no national ID)

## Notes

- Requires a **microphone + speaker** — the demo streams real audio over WebSocket
- Press **Ctrl+C** to end the session
- Post-verification, GPT-4.1 continues the conversation as an agricultural advisor (but no real agent tools are wired yet — that's the orchestrator phase)
