"""Generate sample multi-turn conversation records.

Creates 3+ conversations with agent-source attribution and regionId.
"""

from __future__ import annotations

from datetime import datetime, timezone

CONTAINER_NAME = "conversations"

_NOW = datetime.now(timezone.utc).isoformat()


def generate() -> list[dict]:
    """Return at least 3 sample conversation records."""
    return [
        {
            "id": "conv-001-minh-climate",
            "farmerId": "farmer-001-minh",
            "regionId": "VN-CT-codo",
            "startedAt": "2026-04-10T08:15:00Z",
            "lastMessageAt": "2026-04-10T08:18:30Z",
            "status": "completed",
            "turns": [
                {
                    "turnId": 1,
                    "role": "farmer",
                    "agentSource": None,
                    "message": "Thời tiết hôm nay có ảnh hưởng gì đến lúa của tôi không?",
                    "messageEn": "Will today's weather affect my rice?",
                    "timestamp": "2026-04-10T08:15:00Z",
                },
                {
                    "turnId": 2,
                    "role": "agent",
                    "agentSource": "agent-orchestrator",
                    "message": "Để tôi kiểm tra cảnh báo thời tiết cho vùng Cờ Đỏ.",
                    "messageEn": "Let me check weather alerts for the Cờ Đỏ region.",
                    "timestamp": "2026-04-10T08:15:15Z",
                },
                {
                    "turnId": 3,
                    "role": "agent",
                    "agentSource": "agent-climate-risk",
                    "message": "Cảnh báo: Nhiệt độ dự kiến 37°C hôm nay. Lúa đang giai đoạn trổ bông nên tưới thêm nước vào buổi chiều.",
                    "messageEn": "Alert: Expected temperature 37°C today. Your rice is flowering — add afternoon irrigation.",
                    "timestamp": "2026-04-10T08:16:00Z",
                },
                {
                    "turnId": 4,
                    "role": "farmer",
                    "agentSource": None,
                    "message": "Cảm ơn. Tôi sẽ tưới thêm.",
                    "messageEn": "Thanks. I will irrigate more.",
                    "timestamp": "2026-04-10T08:18:30Z",
                },
            ],
            "createdAt": _NOW,
        },
        {
            "id": "conv-002-thanh-market",
            "farmerId": "farmer-006-thanh",
            "regionId": "VN-AG-chaudoc",
            "startedAt": "2026-04-12T07:30:00Z",
            "lastMessageAt": "2026-04-12T07:35:00Z",
            "status": "completed",
            "turns": [
                {
                    "turnId": 1,
                    "role": "farmer",
                    "agentSource": None,
                    "message": "Giá gạo Jasmine hôm nay bao nhiêu?",
                    "messageEn": "What is today's Jasmine rice price?",
                    "timestamp": "2026-04-12T07:30:00Z",
                },
                {
                    "turnId": 2,
                    "role": "agent",
                    "agentSource": "agent-market-intelligence",
                    "message": "Giá gạo Jasmine 85 tại Châu Đốc hôm nay là 10.500 VND/kg, tăng 2% so với tuần trước.",
                    "messageEn": "Jasmine 85 price in Châu Đốc today is 10,500 VND/kg, up 2% from last week.",
                    "timestamp": "2026-04-12T07:31:00Z",
                },
                {
                    "turnId": 3,
                    "role": "farmer",
                    "agentSource": None,
                    "message": "Có người mua nào đang tìm gạo Jasmine không?",
                    "messageEn": "Are there any buyers looking for Jasmine rice?",
                    "timestamp": "2026-04-12T07:33:00Z",
                },
                {
                    "turnId": 4,
                    "role": "agent",
                    "agentSource": "agent-orchestrator",
                    "message": "Có 1 công ty xuất khẩu đang tìm gạo Jasmine tại An Giang. Bạn muốn tôi kết nối không?",
                    "messageEn": "There is 1 exporter looking for Jasmine in An Giang. Would you like me to connect you?",
                    "timestamp": "2026-04-12T07:34:00Z",
                },
                {
                    "turnId": 5,
                    "role": "farmer",
                    "agentSource": None,
                    "message": "Vâng, xin kết nối giúp tôi.",
                    "messageEn": "Yes, please connect me.",
                    "timestamp": "2026-04-12T07:35:00Z",
                },
            ],
            "createdAt": _NOW,
        },
        {
            "id": "conv-003-binh-advisory",
            "farmerId": "farmer-009-binh",
            "regionId": "VN-DT-caolanh",
            "startedAt": "2026-04-14T06:00:00Z",
            "lastMessageAt": "2026-04-14T06:05:00Z",
            "status": "completed",
            "turns": [
                {
                    "turnId": 1,
                    "role": "farmer",
                    "agentSource": None,
                    "message": "Lúa IR50404 của tôi sắp thu hoạch. Khi nào nên gặt?",
                    "messageEn": "My IR50404 rice is nearly ready. When should I harvest?",
                    "timestamp": "2026-04-14T06:00:00Z",
                },
                {
                    "turnId": 2,
                    "role": "agent",
                    "agentSource": "agent-orchestrator",
                    "message": "Dựa trên ngày trồng 05/12/2025, lúa IR50404 của bạn đã 131 ngày. Khuyến nghị thu hoạch trong 3-5 ngày khi độ ẩm hạt đạt 20-22%.",
                    "messageEn": "Based on your 05-Dec-2025 planting date, your IR50404 is at 131 days. Recommend harvesting in 3-5 days when grain moisture reaches 20-22%.",
                    "timestamp": "2026-04-14T06:02:00Z",
                },
                {
                    "turnId": 3,
                    "role": "farmer",
                    "agentSource": None,
                    "message": "Cảm ơn!",
                    "messageEn": "Thank you!",
                    "timestamp": "2026-04-14T06:05:00Z",
                },
            ],
            "createdAt": _NOW,
        },
    ]
