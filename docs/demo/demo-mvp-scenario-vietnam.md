# Vietnam Demo Scenario — AVIS Asia MVP

## Scenario: Smallholder Rice Farmer, Mekong Delta

### *Voice in the Field: How an AI Village System Helped a Mekong Delta Farmer Protect ₫180M of Rice and Find a Fair Buyer — All Through a Phone Call*

---

## Persona Profile

- **Name:** Nguyễn Văn Minh  
- **Farm:** 1.8 hectares triple-crop rice, Đông Thắng commune, Cờ Đỏ district, Cần Thơ province  
- **Current Crop Value:** ₫216,000,000 (~US$8,600)  
  - **Winter-Spring crop (0.6 ha):** ₫108,000,000 — premium IR 50404, near harvest  
  - **Summer-Autumn crop (0.6 ha):** ₫72,000,000 — seedlings just transplanted  
  - **Autumn-Winter crop (0.6 ha):** ₫36,000,000 — not yet planted  

### Context
- **Family:** Wife (Lan), two children in school. Combined household income ~₫85M/year  
- **Phone:** Feature phone (no smartphone), uses voice calls only  
- **Language:** Vietnamese (Southern dialect)  
- **Literacy:** Can read basic Vietnamese but not comfortable with apps  
- **Cooperative:** Member of Đông Thắng Agricultural Cooperative (120 member farmers)  
- **Pain Points:**
  - Extreme heat events increasingly damage grain quality near harvest  
  - Gets weather warnings too late — usually from neighbours, not official channels  
  - Relies on *thương lái* (middlemen) who set prices with no transparency  
  - Lost 30% of Summer-Autumn crop last year to unexpected heat wave during flowering  
  - Agronomist visits cooperative only once per season  

---

## Pre-Scene: Voice Enrolment (One-Time Setup)

Minh visits the Đông Thắng Cooperative office where a facilitator helps him enrol with AVIS.

### Enrolment Process (Voice-First, No App Required)

1. Minh calls the AVIS local number from his feature phone  
2. Facilitator guides him through **voice biometric enrolment** (Azure Speaker Verification)  
   - Speaks 3 Vietnamese passphrase repetitions for voiceprint creation  
3. Facilitator enters his basic profile on the ops dashboard:  
   - Farm location (GPS from cooperative map), crop type (rice), varieties (IR 50404, OM 18)  
   - Plot sizes, planting dates, typical buyers  
4. **Fallback authentication** registered: name + father's name + cooperative ID  

> **AVIS Architecture Note:** Voiceprint stored in Azure AI Speech service. Profile persisted to Cosmos DB `farmer-profiles` container. No smartphone, no password, no PIN required.

---

## Day 1 — 5:30 AM: Autonomous Climate Alert

Minh receives a short SMS alert (simulated in MVP):

> 📩 **AVIS Cảnh báo KHẨN:**  
> Ruộng IR 50404 giai đoạn chín sáp — nhiệt độ 38.6°C, vượt ngưỡng an toàn.  
> Thiệt hại ước tính: ₫30–40 triệu.  
> ➡ Tưới nước bổ sung NGAY + cân nhắc gặt sớm.  
> Gọi 1900-AVIS để nghe hướng dẫn chi tiết.  
>  
> *("AVIS URGENT Alert: IR 50404 plot at dough stage — temperature 38.6°C, exceeding safe threshold. Estimated loss: ₫30–40M. ➡ Supplemental irrigation NOW + consider early harvest. Call 1900-AVIS for detailed guidance.")*

The SMS delivers the **critical action upfront** — Minh can act immediately without needing to call back. The detailed conversation is available when he's ready.

### Behind-the-Scenes: Autonomous Agent Orchestration

**Climate Risk Agent** (Azure Container Apps) processed overnight data:

| Data Source | Finding | Simulated Source |
|---|---|---|
| Vietnam Meteorological Service forecast | **Temperature spike to 38.6°C** over western Cần Thơ, sustained heat >36°C for 3+ days | Cosmos DB `weather-observations` |
| Farmer profile | IR 50404 at **dough (grain-filling) stage**, expected harvest in ~10 days | Cosmos DB `farmer-profiles` |
| Satellite NDVI | IR 50404 crop health index **0.72** — early stress signal on Winter-Spring plot | Simulated satellite feed |
| Historical pattern | Matches **heat-stress events** that caused 15–30% grain-weight loss during dough stage in Cờ Đỏ | RAG knowledge base |

**Orchestrator Agent** correlated the signals and composed the alert:

- **Climate Risk Agent** → heat-stress severity analysis for dough-stage rice  
- **RAG retrieval** (Azure AI Search) → matched against IRRI heat-stress management guidelines and CGIAR grain-filling advisories  
- Alert severity assessed: **HIGH** (severity 3 — ≥₫30M at risk, grain quality declining)  
- Flagged for **human-in-the-loop** review (ops dashboard notification)  

---

## 6:00 AM — Minh Calls Back: Voice Conversation

Minh dials the AVIS number from his feature phone.

### Authentication (15 seconds)

> 🔊 **AVIS:** *"Xin chào. Xin anh nói để xác nhận danh tính."*  
> ("Hello. Please speak to verify your identity.")  
>  
> 🧑‍🌾 **Minh:** *"Tôi là Nguyễn Văn Minh, hợp tác xã Đông Thắng."*  
>  
> 🔊 **AVIS:** *"Xác nhận thành công. Chào anh Minh."*  

> **Tech:** Azure Speaker Verification matches voiceprint (confidence: 94%). STT (vi-VN) transcribes. Auth token issued. Conversation starts in Cosmos DB `conversations` container.

### Climate Alert Delivery

> 🔊 **AVIS:**  
> *"Anh Minh, hệ thống phát hiện nguy cơ nghiêm trọng cho ruộng lúa IR 50404 vụ Đông Xuân của anh:*  
>  
> *Nhiệt độ đạt 38.6 độ C, vượt ngưỡng an toàn cho lúa đang ở giai đoạn chín sáp. Chất lượng hạt đang giảm — nếu nhiệt tiếp tục, anh có thể mất 15 đến 30% trọng lượng hạt.*  
>  
> *Nếu không hành động, anh có thể mất khoảng 30 đến 40 triệu đồng.*  
>  
> *Hệ thống khuyến cáo 3 bước khẩn cấp:*  
> *Một — tưới nước ruộng thêm 3 đến 5 cen-ti-mét vào buổi chiều để hạ nhiệt.*  
> *Hai — tránh bón phân trong 48 giờ tới.*  
> *Ba — cân nhắc thu hoạch sớm nếu lúa đã chín trên 80 phần trăm."*

Translation:
> "Brother Minh, the system detected a serious risk for your Winter-Spring IR 50404 rice:  
> Temperature reached 38.6°C, exceeding the safe threshold for rice at dough (grain-filling) stage. Grain quality is declining — if heat continues, you may lose 15–30% of grain weight.  
> Without action, you could lose approximately ₫30–40 million.  
> The system recommends 3 urgent steps:  
> 1 — Add 3–5 cm of field water this afternoon to cool the paddy.  
> 2 — Avoid fertiliser application for the next 48 hours.  
> 3 — Consider early harvest if rice is more than 80% mature."

### RAG Grounding

> **Tech:** Recommendations retrieved from Azure AI Search index `avis-rag-knowledge`:
> - IRRI Rice Knowledge Bank — Heat Stress Management  
> - FAO Climate-Smart Agriculture Sourcebook — grain-filling stage advisories  
> - Water management protocols — IRRI Knowledge Bank (web-scraped articles on water management)  
> - Vietnamese climate perceptions report V5 — localised advisory language patterns  

---

## 6:05 AM — Interactive Dialogue (Voice)

> 🧑‍🌾 **Minh:**  
> *"Tưới nước vào buổi chiều hay sáng sớm tốt hơn? Tôi sợ nước nóng làm hại thêm."*  
> ("Is it better to irrigate in the afternoon or early morning? I'm worried hot water will cause more damage.")

### Orchestrator Agent Processing

1. STT transcribes Vietnamese → Orchestrator receives intent  
2. Orchestrator queries **Climate Risk Agent** with Minh's farm profile (Cosmos DB):  
   - Plot GPS coordinates → identifies the Winter-Spring IR 50404 plot  
   - Temperature trend data → peak heat in early afternoon, cooling by late afternoon  
3. RAG search retrieves IRRI water management guidance on irrigation timing during heat stress  
4. GPT-4.1 composes response in Minh's conversational Vietnamese  

> 🔊 **AVIS:**  
> *"Tưới vào buổi chiều muộn, khoảng 3 đến 4 giờ, là tốt nhất. Lúc đó nhiệt độ bắt đầu giảm nên nước sẽ mát hơn. Tưới buổi sáng sớm cũng được nhưng nước sẽ nóng lên nhanh khi trời nắng. Giữ mực nước 3 đến 5 cen-ti-mét qua đêm. Nếu anh cần hỗ trợ, tôi có thể thông báo cho hợp tác xã."*  
>  
> ("Irrigating in the late afternoon, around 3–4 PM, is best. By then the temperature starts dropping so the water will be cooler. Early morning is also OK but the water heats up quickly in the sun. Keep water level at 3–5 cm overnight. If you need help, I can notify the cooperative.")

> 🧑‍🌾 **Minh:**  
> *"Được rồi, tôi sẽ tưới chiều nay. Mà cho tôi hỏi — lúa IR 50404 sắp thu hoạch rồi, nếu gặt sớm được không?"*  
> ("OK, I'll irrigate this afternoon. But let me ask — the IR 50404 is nearly ready to harvest, can I harvest early?")

> 🔊 **AVIS:**  
> *"Theo dữ liệu, lúa IR 50404 của anh hiện ở giai đoạn chín sáp, còn khoảng 10 ngày nữa mới đạt độ ẩm thu hoạch tối ưu. Thu hoạch sớm bây giờ sẽ giảm khoảng 15% trọng lượng hạt do hạt chưa đầy đủ, nhưng tốt hơn là mất 30% nếu nhiệt tiếp tục cao.*  
>  
> *Khuyến cáo: tưới nước hạ nhiệt trước và tránh bón phân. Nếu sau 24 giờ mà nhiệt độ vẫn trên 37 độ, thì gặt sớm là lựa chọn hợp lý."*

Translation:
> "Based on the data, your IR 50404 is currently at the dough stage, approximately 10 days from optimal harvest moisture. Harvesting early now would reduce grain weight by ~15% due to incomplete grain filling, but that is better than losing 30% if high temperatures continue.  
> Recommendation: irrigate to cool the field first and avoid fertiliser. If after 24 hours temperature is still above 37°C, then early harvest is a reasonable choice."

---

## Day 2 — 4:00 PM: Market Intelligence (Buyer-Seller Matching)

After irrigating and monitoring temperatures, Minh decides to harvest early to preserve grain quality. He calls AVIS to explore selling options for his near-harvest rice.

> 🧑‍🌾 **Minh:**  
> *"Lúa IR 50404 của tôi sắp thu hoạch. Giá thương lái đang trả bao nhiêu? Có ai mua giá tốt hơn không?"*  
> ("My IR 50404 rice is almost ready to harvest. What price are middlemen paying? Is there anyone buying at a better price?")

### Market Intelligence Agent Activated

**Orchestrator** routes to **Market Intelligence Agent** which:

1. Retrieves current simulated market data from Cosmos DB:  
   - Middlemen (*thương lái*) offering: **₫6,800/kg** for wet paddy  
   - Cooperative aggregated price: **₫7,200/kg**  
   - Direct buyer (Cần Thơ rice mill): **₫7,600/kg** for lots ≥5 tonnes  
   - Export company (via cooperative): **₫8,100/kg** for SRP-certified lots  

2. Calculates Minh's scenario:  
   - Expected yield from 0.6 ha Winter-Spring: ~3.6 tonnes  
   - Middleman revenue: ₫24,480,000  
   - Direct buyer revenue: ₫27,360,000 (+₫2,880,000)  

### Privacy-Gated Consent Flow

> 🔊 **AVIS:**  
> *"Hiện tại có 3 lựa chọn cho anh:*  
>  
> *Một — thương lái đang trả 6,800 đồng một ký. Với 3.6 tấn, anh được khoảng 24 triệu 5.*  
>  
> *Hai — công ty xay xát tại Cần Thơ trả 7,600 đồng, nhưng yêu cầu tối thiểu 5 tấn. Anh có thể gom chung với hàng xóm qua hợp tác xã.*  
>  
> *Ba — có một công ty xuất khẩu trả 8,100 đồng cho lúa có chứng nhận SRP, nhưng lô của anh chưa có chứng nhận này.*  
>  
> *Nếu anh muốn, tôi có thể kiểm tra xem công ty xay xát có sẵn sàng nhận lô của anh chung với nông dân khác trong hợp tác xã không. Nhưng trước tiên tôi cần sự đồng ý của anh để chia sẻ thông tin cơ bản — tên, sản lượng, loại lúa — với bên mua. Anh có đồng ý không?"*

Translation:
> "Currently there are 3 options:  
> 1 — Middlemen are paying ₫6,800/kg. For your 3.6 tonnes, that's about ₫24.5M.  
> 2 — A rice mill in Cần Thơ pays ₫7,600/kg but requires minimum 5 tonnes. You could aggregate with neighbours through the cooperative.  
> 3 — An export company pays ₫8,100/kg for SRP-certified lots, but your lot doesn't have this certification yet.  
>  
> If you'd like, I can check whether the rice mill is willing to accept your lot aggregated with other cooperative farmers. But first I need your consent to share basic information — name, quantity, variety — with the buyer. Do you agree?"

> 🧑‍🌾 **Minh:** *"Đồng ý, chia sẻ được."* ("Agreed, you can share.")

> **Tech:** Consent recorded in Cosmos DB `matching-records` container with timestamp, farmer ID, buyer ID, and scope of data shared. **Privacy-gated consent model** — buyer details only released after farmer agrees AND buyer confirms willingness to receive and disclose their detail.

> 🔊 **AVIS:**  
> *"Đã ghi nhận. Tôi sẽ gửi thông tin đến công ty xay xát. Khi họ phản hồi, tôi sẽ gọi lại cho anh. Thường trong vòng 4 đến 6 giờ."*  
> ("Noted. I will send the information to the rice mill. When they respond, I'll call you back. Usually within 4–6 hours.")

---

## Day 3 — Outcome & Validation

### Climate Outcome

| Metric | Value |
|---|---|
| Peak temperature recorded | **38.6°C** (severity 3 — High) |
| Irrigation applied | **3–5 cm** late afternoon (field cooled overnight) |
| Grain-weight loss (with action) | **~10%** vs projected 30% without action |
| NDVI crop health after event | **0.69** (minor stress, recovering) |
| Yield preserved | **~85%** of expected (early harvest at ~90% maturity) |
| **Estimated loss prevented** | **₫25–35M** (~US$1,000–1,400) |

### Market Outcome

| Metric | Value |
|---|---|
| Middleman offer (baseline) | ₫6,800/kg → ₫24.5M total |
| Cooperative aggregated deal achieved | ₫7,400/kg → ₫26.6M total |
| **Additional income from better matching** | **₫2.1M** (~US$84) |
| Time to find buyer | **6 hours** (vs. 3–5 days at farmgate) |

### Combined Impact for Minh

> **Total value protected and gained: ~₫27–37M (~US$1,100–1,500)**  
> This represents **32–44% of his annual household income**.

---

## Monitoring & Observability

**Operations Dashboard** (ops team view) records:

| Trace Point | Data |
|---|---|
| Voice authentication | Speaker Verification confidence 94%, latency 1.2s |
| STT transcription | Vietnamese (vi-VN) Southern dialect, WER: 12% |
| Climate alert generation | 3 data sources correlated (temperature + crop stage + satellite), RAG: 4 documents retrieved |
| Agent call chain | Orchestrator → Climate Risk → RAG → Market Intelligence |
| Consent event | Farmer consent recorded at timestamp, scope: name + quantity + variety |
| End-to-end latency | Voice input → spoken response: 3.8s average |
| Token usage | GPT-4.1: ~2,400 tokens per turn (prompt + completion) |

**Application Insights** distributed trace shows the full orchestration flow for each conversation turn — viewable in real-time on the ops dashboard.

---

## Regional Scale Projection

- Climate Risk Agent identified **23 additional farms** in Cờ Đỏ district with rice at similar growth stage and heat exposure  
- Proactive heat-stress alerts issued to all enrolled farmers in the commune  
- **Aggregate potential impact:** ₫580M grain-quality loss prevented across the cooperative  
- Cooperative chairman received a summary alert on the ops dashboard  

---

## What This Demo Validates

| MVP Success Criteria | How This Scenario Demonstrates It |
|---|---|
| **Voice-first, last-mile inclusion** | Feature phone, no app, no smartphone, Vietnamese voice conversation |
| **Voice biometric authentication** | Speaker Verification enrolment + recognition, personal info fallback |
| **Climate risk intelligence** | Multi-source correlation (weather + farmer crop stage + satellite + historical), RAG-grounded advice |
| **Market transparency** | Price comparison across 3 channels, cooperative aggregation guidance |
| **Privacy-gated consent** | Explicit farmer consent before sharing data with buyers |
| **RAG-grounded recommendations** | Advice sourced from curated FAO/IRRI/CGIAR Vietnam documents |
| **Human-in-the-loop** | Critical alert flagged for ops team review before delivery |
| **Agentic orchestration** | Orchestrator composing Climate Risk + Market Intelligence + RAG in real-time |
| **Ops observability** | Full distributed trace of every agent interaction viewable in dashboard |
| **Extensible architecture** | Same system, same agents — different region, crop, and language |
