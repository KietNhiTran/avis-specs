"""Buyer profile seed data for the AVIS Asia prototype."""

from datetime import datetime, timezone


def generate_buyer_profiles() -> list[dict]:
    """Generate 5 realistic Vietnamese commodity buyer profiles."""
    now = datetime.now(timezone.utc).isoformat()

    buyers = [
        {
            "id": "buyer-001",
            "buyerId": "buyer-001",
            "businessInfo": {
                "companyName": "Công ty TNHH Lương thực Mekong Xanh",
                "contactPerson": "Trần Quốc Bảo",
                "phoneNumber": "+84-912-555-001",
                "email": "bao.tran@mekongxanh.vn",
                "address": "123 Đường 30/4, P. Xuân Khánh, Q. Ninh Kiều, TP Cần Thơ",
                "businessType": "wholesaler",
            },
            "collectionPoint": {
                "location": {"type": "Point", "coordinates": [105.7469, 10.0452]},
                "address": "Kho Mekong Xanh, KCN Trà Nóc 2, Cần Thơ",
            },
            "preferences": {
                "cropTypes": ["rice"],
                "varieties": ["IR50404", "OM5451", "Jasmine85"],
                "minQuantityTons": 5.0,
                "maxQuantityTons": 100.0,
                "qualityGrade": "standard",
                "maxMoisturePercent": 14.0,
            },
            "pricing": {
                "currency": "VND",
                "pricePerKgMin": 7500,
                "pricePerKgMax": 9000,
                "lastUpdated": now,
            },
            "paymentTerms": {
                "paymentMethod": "bank-transfer",
                "paymentDays": 7,
                "advancePaymentPercent": 30,
            },
            "reliabilityScore": 4.5,
            "totalTransactions": 2340,
            "consentStatus": "not-requested",
            "registeredAt": now,
            "status": "active",
        },
        {
            "id": "buyer-002",
            "buyerId": "buyer-002",
            "businessInfo": {
                "companyName": "Đại lý Lúa gạo Phương Nam",
                "contactPerson": "Lê Thị Hương",
                "phoneNumber": "+84-912-555-002",
                "email": "huong.le@phuongnam-rice.vn",
                "address": "45 Trần Hưng Đạo, TX Long Mỹ, tỉnh Hậu Giang",
                "businessType": "broker",
            },
            "collectionPoint": {
                "location": {"type": "Point", "coordinates": [105.6230, 9.6780]},
                "address": "Nhà máy xay xát Phương Nam, Hậu Giang",
            },
            "preferences": {
                "cropTypes": ["rice"],
                "varieties": ["ST24", "ST25"],
                "minQuantityTons": 2.0,
                "maxQuantityTons": 50.0,
                "qualityGrade": "premium",
                "maxMoisturePercent": 13.5,
            },
            "pricing": {
                "currency": "VND",
                "pricePerKgMin": 9500,
                "pricePerKgMax": 12000,
                "lastUpdated": now,
            },
            "paymentTerms": {
                "paymentMethod": "cash",
                "paymentDays": 0,
                "advancePaymentPercent": 100,
            },
            "reliabilityScore": 4.8,
            "totalTransactions": 890,
            "consentStatus": "not-requested",
            "registeredAt": now,
            "status": "active",
        },
        {
            "id": "buyer-003",
            "buyerId": "buyer-003",
            "businessInfo": {
                "companyName": "Công ty CP Xuất nhập khẩu Gạo Sài Gòn",
                "contactPerson": "Nguyễn Minh Đức",
                "phoneNumber": "+84-912-555-003",
                "email": "duc.nguyen@saigonrice-export.vn",
                "address": "78 Nguyễn Huệ, Q.1, TP Hồ Chí Minh",
                "businessType": "exporter",
            },
            "collectionPoint": {
                "location": {"type": "Point", "coordinates": [106.6297, 10.8231]},
                "address": "Cảng Cát Lái, TP Thủ Đức, TP HCM",
            },
            "preferences": {
                "cropTypes": ["rice"],
                "varieties": ["ST25", "Jasmine85", "OM18"],
                "minQuantityTons": 20.0,
                "maxQuantityTons": 500.0,
                "qualityGrade": "export",
                "maxMoisturePercent": 13.0,
            },
            "pricing": {
                "currency": "VND",
                "pricePerKgMin": 10000,
                "pricePerKgMax": 14000,
                "lastUpdated": now,
            },
            "paymentTerms": {
                "paymentMethod": "bank-transfer",
                "paymentDays": 14,
                "advancePaymentPercent": 20,
            },
            "reliabilityScore": 4.2,
            "totalTransactions": 4560,
            "consentStatus": "not-requested",
            "registeredAt": now,
            "status": "active",
        },
        {
            "id": "buyer-004",
            "buyerId": "buyer-004",
            "businessInfo": {
                "companyName": "HTX Nông nghiệp Tân Phát",
                "contactPerson": "Phạm Văn Hải",
                "phoneNumber": "+84-912-555-004",
                "email": "hai.pham@tanphat-coop.vn",
                "address": "Ấp 3, xã Phú Tân, huyện Châu Thành, tỉnh Sóc Trăng",
                "businessType": "cooperative",
            },
            "collectionPoint": {
                "location": {"type": "Point", "coordinates": [105.8940, 9.5980]},
                "address": "Kho HTX Tân Phát, Sóc Trăng",
            },
            "preferences": {
                "cropTypes": ["rice"],
                "varieties": ["ST25", "ST24", "OM5451", "IR50404"],
                "minQuantityTons": 1.0,
                "maxQuantityTons": 30.0,
                "qualityGrade": "standard",
                "maxMoisturePercent": 14.5,
            },
            "pricing": {
                "currency": "VND",
                "pricePerKgMin": 7000,
                "pricePerKgMax": 11000,
                "lastUpdated": now,
            },
            "paymentTerms": {
                "paymentMethod": "cash",
                "paymentDays": 3,
                "advancePaymentPercent": 50,
            },
            "reliabilityScore": 4.6,
            "totalTransactions": 560,
            "consentStatus": "not-requested",
            "registeredAt": now,
            "status": "active",
        },
        {
            "id": "buyer-005",
            "buyerId": "buyer-005",
            "businessInfo": {
                "companyName": "Công ty TNHH Chế biến Gạo Hoàng Gia",
                "contactPerson": "Hoàng Thị Mai",
                "phoneNumber": "+84-912-555-005",
                "email": "mai.hoang@hoanggia-rice.vn",
                "address": "56 Lê Lợi, TP Sóc Trăng, tỉnh Sóc Trăng",
                "businessType": "processor",
            },
            "collectionPoint": {
                "location": {"type": "Point", "coordinates": [105.9800, 9.6040]},
                "address": "Nhà máy chế biến Hoàng Gia, Sóc Trăng",
            },
            "preferences": {
                "cropTypes": ["rice"],
                "varieties": ["ST25", "OM18", "Jasmine85"],
                "minQuantityTons": 10.0,
                "maxQuantityTons": 200.0,
                "qualityGrade": "premium",
                "maxMoisturePercent": 13.5,
            },
            "pricing": {
                "currency": "VND",
                "pricePerKgMin": 9000,
                "pricePerKgMax": 13000,
                "lastUpdated": now,
            },
            "paymentTerms": {
                "paymentMethod": "bank-transfer",
                "paymentDays": 10,
                "advancePaymentPercent": 25,
            },
            "reliabilityScore": 4.4,
            "totalTransactions": 1200,
            "consentStatus": "not-requested",
            "registeredAt": now,
            "status": "active",
        },
    ]

    return buyers