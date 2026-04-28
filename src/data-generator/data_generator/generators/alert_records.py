"""Generate sample alert records across severity levels.

Creates 4 alerts with varying severity (Low → Critical), remediation text,
source references, and ISO-based regionId.  Dates are relative to "now" so
the data stays fresh on every re-run.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

CONTAINER_NAME = "alert-records"

_NOW = datetime.now(timezone.utc)
_NOW_ISO = _NOW.isoformat()


def generate() -> list[dict]:
    """Return 4 alert record documents across severity levels."""
    return [
        {
            "id": "alert-001-codo-heat",
            "regionId": "VN-CT-codo",
            "alertType": "climate",
            "severity": 3,
            "severityLabel": "High",
            "title": "Nhiệt độ cao — ảnh hưởng giai đoạn chín sáp",
            "titleEn": "High Temperature — Grain-Filling (Dough) Stage Impact",
            "description": (
                "Nhiệt độ đạt 38.6°C, vượt ngưỡng an toàn cho lúa đang giai đoạn chín sáp. "
                "Chất lượng hạt đang giảm — cân nhắc thu hoạch sớm."
            ),
            "descriptionEn": (
                "Temperature reached 38.6°C, exceeding safe threshold for rice in dough "
                "(grain-filling) stage. Grain quality declining — consider early harvest."
            ),
            "remediation": (
                "1. Tưới nước ruộng thêm 3-5 cm vào buổi chiều\n"
                "2. Tránh bón phân trong 48 giờ tới\n"
                "3. Cân nhắc thu hoạch sớm nếu lúa đã chín >80%\n"
                "4. Kiểm tra lại sau 2 ngày"
            ),
            "remediationEn": (
                "1. Add 3-5 cm field water in the afternoon\n"
                "2. Avoid fertiliser application for 48 hours\n"
                "3. Consider early harvest if rice is >80% mature\n"
                "4. Re-check in 2 days"
            ),
            "sourceReferences": [
                "IRRI Rice Knowledge Bank — Heat Stress Management",
                "FAO Climate-Smart Agriculture Sourcebook",
            ],
            "affectedFarmerIds": ["farmer-001-minh", "farmer-002-lan", "farmer-004-hoa"],
            "triggeredAt": (_NOW - timedelta(hours=12)).isoformat(),
            "expiresAt": (_NOW + timedelta(days=3)).isoformat(),
            "status": "active",
            "createdAt": _NOW_ISO,
        },
        {
            "id": "alert-002-chaudoc-flood",
            "regionId": "VN-AG-chaudoc",
            "alertType": "climate",
            "severity": 4,
            "severityLabel": "Critical",
            "title": "Nguy cơ ngập lụt — lượng mưa bất thường",
            "titleEn": "Flood Risk — Abnormal Rainfall",
            "description": "Lượng mưa tích lũy 3 ngày đạt 250mm, vượt xa mức trung bình. Nguy cơ ngập ruộng nghiêm trọng.",
            "descriptionEn": "3-day cumulative rainfall reached 250mm, far above average. Severe field flooding risk.",
            "remediation": "1. Mở cống thoát nước ruộng ngay lập tức\n2. Thu hoạch sớm nếu lúa đã chín >80%\n3. Liên hệ hợp tác xã để hỗ trợ bơm nước\n4. Di chuyển vật tư ra khỏi vùng trũng",
            "remediationEn": "1. Open field drainage gates immediately\n2. Early harvest if rice is >80% mature\n3. Contact cooperative for water pump support\n4. Move supplies from low-lying areas",
            "sourceReferences": [
                "FAO Flood Management in Rice Systems",
                "CGIAR Mekong Delta Flood Resilience Guidelines",
            ],
            "affectedFarmerIds": ["farmer-006-thanh", "farmer-007-duc"],
            "triggeredAt": (_NOW - timedelta(days=2)).isoformat(),
            "expiresAt": (_NOW + timedelta(days=5)).isoformat(),
            "status": "active",
            "createdAt": _NOW_ISO,
        },
        {
            "id": "alert-003-caolanh-drought",
            "regionId": "VN-DT-caolanh",
            "alertType": "climate",
            "severity": 2,
            "severityLabel": "Moderate",
            "title": "Thiếu mưa kéo dài — theo dõi hạn hán",
            "titleEn": "Prolonged Rainfall Deficit — Drought Monitoring",
            "description": "Không có mưa đáng kể trong 14 ngày liên tiếp. Độ ẩm đất giảm dần.",
            "descriptionEn": "No significant rainfall in 14 consecutive days. Soil moisture declining.",
            "remediation": "1. Tăng tần suất tưới lên 2 lần/ngày\n2. Áp dụng lớp che phủ để giữ ẩm\n3. Giảm mật độ gieo nếu đang chuẩn bị vụ mới",
            "remediationEn": "1. Increase irrigation to twice daily\n2. Apply mulch to retain moisture\n3. Reduce seeding density if preparing new season",
            "sourceReferences": [
                "IRRI Water Management in Rice",
                "FAO Drought Impact Mitigation — Southeast Asia",
            ],
            "affectedFarmerIds": ["farmer-008-mai", "farmer-009-binh"],
            "triggeredAt": (_NOW - timedelta(days=4)).isoformat(),
            "expiresAt": (_NOW + timedelta(days=10)).isoformat(),
            "status": "active",
            "createdAt": _NOW_ISO,
        },
        {
            "id": "alert-004-thotnot-pest",
            "regionId": "VN-CT-thotnot",
            "alertType": "climate",
            "severity": 1,
            "severityLabel": "Low",
            "title": "Điều kiện thuận lợi cho sâu bệnh — theo dõi",
            "titleEn": "Pest-Favourable Conditions — Monitoring",
            "description": "Độ ẩm cao (88%) kết hợp nhiệt độ 30°C tạo điều kiện cho rầy nâu và đạo ôn.",
            "descriptionEn": "High humidity (88%) combined with 30°C creates conditions favourable for brown planthopper and blast disease.",
            "remediation": "1. Kiểm tra ruộng hàng ngày để phát hiện sớm\n2. Chuẩn bị thuốc trừ sâu sinh học\n3. Giảm lượng phân đạm bón thúc",
            "remediationEn": "1. Daily field inspection for early detection\n2. Prepare biological pesticides\n3. Reduce nitrogen top-dressing",
            "sourceReferences": [
                "IRRI Rice Doctor — Brown Planthopper",
                "FAO Integrated Pest Management for Rice",
            ],
            "affectedFarmerIds": ["farmer-003-hung", "farmer-005-tuan"],
            "triggeredAt": (_NOW - timedelta(days=1)).isoformat(),
            "expiresAt": (_NOW + timedelta(days=6)).isoformat(),
            "status": "active",
            "createdAt": _NOW_ISO,
        },
    ]
