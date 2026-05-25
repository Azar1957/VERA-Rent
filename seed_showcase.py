"""Seed script: load 10 sample equipment items into the showcase."""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app import create_app
from models_showcase import create_equipment_showcase, add_equipment_image, publish_equipment
from models import create_user, get_user_by_email

SAMPLE_EQUIPMENT = [
    {
        "title": "Экскаватор Hitachi ZX130",
        "category": "excavator",
        "engine_type": "diesel",
        "description": "Гусеничный экскаватор Hitachi ZX130 в отличном состоянии. Идеально подходит для земляных работ, рытья котлованов и траншей. Регулярное ТО, все документы в порядке.",
        "year": 2020,
        "hours": 1240,
        "weight_kg": 12500,
        "power_kw": 90,
        "depth_capacity": 5.5,
        "has_gps": True,
        "has_telematics": True,
        "certificates": ["CE", "TÜV"],
        "price_hour": 65,
        "price_day": 450,
        "price_week": 2800,
        "price_month": 9500,
        "deposit": 2000,
        "delivery": "included",
        "delivery_radius_km": 150,
        "location": "Berlin, Germany",
        "lat": 52.5200,
        "lon": 13.4050,
        "features": "Ковш 0.6 м³, гидромолот, быстросъём",
        "insurance_included": True,
    },
    {
        "title": "Погрузчик Caterpillar 950M",
        "category": "loader",
        "engine_type": "diesel",
        "description": "Фронтальный погрузчик CAT 950M. Мощный и надёжный, подходит для работы с сыпучими материалами, погрузки/разгрузки. Кондиционер в кабине.",
        "year": 2019,
        "hours": 3200,
        "weight_kg": 18500,
        "power_kw": 153,
        "depth_capacity": 0,
        "has_gps": True,
        "has_telematics": False,
        "certificates": ["CE"],
        "price_hour": 80,
        "price_day": 550,
        "price_week": 3500,
        "price_month": 12000,
        "deposit": 3000,
        "delivery": "separate",
        "delivery_radius_km": 100,
        "location": "München, Germany",
        "lat": 48.1351,
        "lon": 11.5820,
        "features": "Ковш 3.2 м³, вилы для паллет, кондиционер",
        "insurance_included": False,
    },
    {
        "title": "Кран Liebherr LTM 1100",
        "category": "crane",
        "engine_type": "diesel",
        "description": "Автокран Liebherr LTM 1100 грузоподъёмностью 100 тонн. Телескопическая стрела 60 м. Полный комплект противовесов. Оператор предоставляется по запросу.",
        "year": 2018,
        "hours": 5600,
        "weight_kg": 60000,
        "power_kw": 370,
        "depth_capacity": 100,
        "has_gps": True,
        "has_telematics": True,
        "certificates": ["CE", "TÜV", "ISO 9001"],
        "price_hour": 250,
        "price_day": 1800,
        "price_week": 10000,
        "price_month": 35000,
        "deposit": 10000,
        "delivery": "included",
        "delivery_radius_km": 200,
        "location": "Hamburg, Germany",
        "lat": 53.5511,
        "lon": 9.9937,
        "features": "Стрела 60 м, противовесы 40 т, джиб 18 м",
        "insurance_included": True,
    },
    {
        "title": "Бульдозер Komatsu D65EX",
        "category": "bulldozer",
        "engine_type": "diesel",
        "description": "Гусеничный бульдозер Komatsu D65EX-18. Отличная тяговая сила, система автоматического нивелирования. Подходит для планировки площадок и дорожного строительства.",
        "year": 2021,
        "hours": 800,
        "weight_kg": 20000,
        "power_kw": 153,
        "depth_capacity": 0,
        "has_gps": True,
        "has_telematics": True,
        "certificates": ["CE"],
        "price_hour": 90,
        "price_day": 650,
        "price_week": 4000,
        "price_month": 14000,
        "deposit": 3500,
        "delivery": "separate",
        "delivery_radius_km": 120,
        "location": "Frankfurt, Germany",
        "lat": 50.1109,
        "lon": 8.6821,
        "features": "Отвал SU, рыхлитель, GPS-нивелирование",
        "insurance_included": False,
    },
    {
        "title": "Самосвал Volvo FMX 460",
        "category": "dump_truck",
        "engine_type": "diesel",
        "description": "Самосвал Volvo FMX 460 8x4 с кузовом 20 м³. Идеален для перевозки грунта, щебня, песка. Полный привод, блокировка дифференциалов.",
        "year": 2022,
        "hours": 450,
        "weight_kg": 32000,
        "power_kw": 338,
        "depth_capacity": 0,
        "has_gps": True,
        "has_telematics": True,
        "certificates": ["CE", "Euro 6"],
        "price_hour": 70,
        "price_day": 480,
        "price_week": 3000,
        "price_month": 10000,
        "deposit": 2500,
        "delivery": "included",
        "delivery_radius_km": 200,
        "location": "Köln, Germany",
        "lat": 50.9375,
        "lon": 6.9603,
        "features": "Кузов 20 м³, полный привод 8x4, обогрев кузова",
        "insurance_included": True,
    },
    {
        "title": "Виброплита Wacker Neuson DPU 6555",
        "category": "vibroplate",
        "engine_type": "diesel",
        "description": "Реверсивная виброплита Wacker Neuson DPU 6555. Центробежная сила 65 кН. Подходит для уплотнения грунта, асфальта, гравия на строительных площадках.",
        "year": 2023,
        "hours": 120,
        "weight_kg": 480,
        "power_kw": 7,
        "depth_capacity": 0,
        "has_gps": False,
        "has_telematics": False,
        "certificates": ["CE"],
        "price_hour": 15,
        "price_day": 95,
        "price_week": 550,
        "price_month": 1800,
        "deposit": 500,
        "delivery": "negotiable",
        "delivery_radius_km": 50,
        "location": "Stuttgart, Germany",
        "lat": 48.7758,
        "lon": 9.1829,
        "features": "Реверсивная, центробежная сила 65 кН, транспортные колёса",
        "insurance_included": False,
    },
    {
        "title": "Телескопический погрузчик Manitou MT 1440",
        "category": "telehandler",
        "engine_type": "diesel",
        "description": "Телескопический погрузчик Manitou MT 1440 с высотой подъёма 14 м и грузоподъёмностью 4 тонны. Универсальная машина для строительства и складских работ.",
        "year": 2020,
        "hours": 2100,
        "weight_kg": 11500,
        "power_kw": 97,
        "depth_capacity": 4.0,
        "has_gps": False,
        "has_telematics": True,
        "certificates": ["CE", "TÜV"],
        "price_hour": 55,
        "price_day": 380,
        "price_week": 2400,
        "price_month": 8000,
        "deposit": 2000,
        "delivery": "separate",
        "delivery_radius_km": 80,
        "location": "Düsseldorf, Germany",
        "lat": 51.2277,
        "lon": 6.7735,
        "features": "Вилы, ковш, люлька для персонала, высота подъёма 14 м",
        "insurance_included": True,
    },
    {
        "title": "Мини-экскаватор Kubota KX080-4",
        "category": "mini_excavator",
        "engine_type": "diesel",
        "description": "Компактный мини-экскаватор Kubota KX080-4. Нулевой вылет хвостовой части. Идеален для работы в стеснённых условиях, ландшафтного дизайна, прокладки коммуникаций.",
        "year": 2022,
        "hours": 650,
        "weight_kg": 8200,
        "power_kw": 48,
        "depth_capacity": 4.2,
        "has_gps": False,
        "has_telematics": False,
        "certificates": ["CE"],
        "price_hour": 40,
        "price_day": 280,
        "price_week": 1700,
        "price_month": 5500,
        "deposit": 1500,
        "delivery": "included",
        "delivery_radius_km": 100,
        "location": "Leipzig, Germany",
        "lat": 51.3397,
        "lon": 12.3731,
        "features": "Ковш 0.3 м³, быстросъём, нулевой вылет, кондиционер",
        "insurance_included": False,
    },
    {
        "title": "Генератор Atlas Copco QAS 150",
        "category": "generator",
        "engine_type": "diesel",
        "description": "Дизельный генератор Atlas Copco QAS 150 мощностью 150 кВА. Шумоизолированный корпус, автоматический запуск. Подходит для строительных площадок и мероприятий.",
        "year": 2021,
        "hours": 900,
        "weight_kg": 2800,
        "power_kw": 120,
        "depth_capacity": 0,
        "has_gps": True,
        "has_telematics": True,
        "certificates": ["CE", "ISO 8528"],
        "price_hour": 25,
        "price_day": 180,
        "price_week": 1100,
        "price_month": 3800,
        "deposit": 1000,
        "delivery": "included",
        "delivery_radius_km": 150,
        "location": "Dresden, Germany",
        "lat": 51.0504,
        "lon": 13.7373,
        "features": "150 кВА, шумоизоляция 68 дБ, автозапуск, бак 400 л",
        "insurance_included": True,
    },
    {
        "title": "Электрический экскаватор Volvo EC230 Electric",
        "category": "excavator",
        "engine_type": "electric",
        "description": "Полностью электрический гусеничный экскаватор Volvo EC230 Electric. Нулевые выбросы, низкий уровень шума. Идеален для работы в городских условиях и на экологически чувствительных объектах.",
        "year": 2024,
        "hours": 180,
        "weight_kg": 23000,
        "power_kw": 150,
        "depth_capacity": 6.8,
        "has_gps": True,
        "has_telematics": True,
        "certificates": ["CE", "TÜV", "ISO 14001"],
        "price_hour": 120,
        "price_day": 850,
        "price_week": 5200,
        "price_month": 18000,
        "deposit": 5000,
        "delivery": "included",
        "delivery_radius_km": 100,
        "location": "Nürnberg, Germany",
        "lat": 49.4521,
        "lon": 11.0767,
        "features": "Батарея 300 кВтч, быстрая зарядка, ковш 1.2 м³, нулевые выбросы",
        "insurance_included": True,
        "special_conditions": "Требуется зарядная станция на объекте (CCS2, мин. 150 кВт)",
    },
]


def seed():
    app = create_app()
    with app.app_context():
        # Ensure we have test users
        admin = get_user_by_email("admin@vera-rent.com")
        if not admin:
            admin = create_user("admin@vera-rent.com", "admin123", "owner", "VERA Admin")
            print(f"Created admin user: admin@vera-rent.com / admin123 (ID: {admin['id']})")
        
        renter = get_user_by_email("renter@vera-rent.com")
        if not renter:
            renter = create_user("renter@vera-rent.com", "renter123", "renter", "Test Renter")
            print(f"Created renter user: renter@vera-rent.com / renter123 (ID: {renter['id']})")
        
        owner = get_user_by_email("owner@vera-rent.com")
        if not owner:
            owner = create_user("owner@vera-rent.com", "owner123", "owner", "VERA Equipment GmbH")
            print(f"Created owner user: owner@vera-rent.com / owner123 (ID: {owner['id']})")
        
        owner_id = owner["id"]
        print(f"Using owner_id: {owner_id}")
        
        for i, data in enumerate(SAMPLE_EQUIPMENT):
            eq = create_equipment_showcase(owner_id, data)
            eid = eq["id"]
            
            # Mark as active (bypass image requirement for demo)
            from db import gset
            import json
            eq["status"] = "available"
            eq["is_active"] = True
            eq["image_count"] = 3  # Fake for demo
            gset("Equipment", (str(eid),), json.dumps(eq, ensure_ascii=False))
            gset("EqActive", (str(eid),), "1")
            
            title_safe = eq['title'].encode('ascii', 'replace').decode('ascii')
            loc_safe = eq['location'].encode('ascii', 'replace').decode('ascii')
            print(f"  [{i+1}/10] Created: {title_safe} (ID: {eid}, EUR {eq['price_day']}/day, {loc_safe})")
        
        print("\n=== 10 sample equipment items loaded successfully! ===")
        print("   Open http://localhost:3000/showcase to view the showcase")


if __name__ == "__main__":
    seed()
