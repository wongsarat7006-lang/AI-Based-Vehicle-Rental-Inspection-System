"""ใส่ข้อมูลเริ่มต้น: ผู้ใช้, ความคุ้มครอง, เกณฑ์ราคาอ้างอิง 5 ประเภท x 3 ระดับ, รถและรายการเช่าตัวอย่าง

    python scripts/seed.py            # ใส่ข้อมูลถ้ายังไม่มี
    python scripts/seed.py --reset    # ล้างฐานข้อมูลแล้วใส่ใหม่
"""
from __future__ import annotations

import secrets
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select  # noqa: E402

from app import models as m  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.security import hash_password  # noqa: E402

# เกณฑ์ราคาอ้างอิง (บาท) — ปรับให้ตรงกับข้อมูลที่ได้จากอู่/ร้านเช่ารถจริงผ่านหน้า Admin
REFERENCES = {
    "scratch": {"minor": (500, 1500, "รอยขีดข่วนตื้น ไม่ถึงสีรองพื้น ขัดลบได้"),
                "moderate": (1500, 3500, "รอยลึกถึงสีรองพื้น ต้องทำสีเฉพาะจุด"),
                "severe": (3500, 8000, "รอยยาว/ลึกถึงเนื้อโลหะ ต้องทำสีทั้งชิ้น")},
    "dent": {"minor": (800, 2000, "บุบเล็ก สีไม่แตก ดึงบุบได้ (PDR)"),
             "moderate": (2000, 5000, "บุบปานกลาง ต้องเคาะและทำสี"),
             "severe": (5000, 15000, "บุบใหญ่/ยับ อาจต้องเปลี่ยนชิ้นส่วน")},
    "crack": {"minor": (800, 2000, "ร้าวเล็กที่กันชน/พลาสติก"),
              "moderate": (2000, 5000, "ร้าวยาว ต้องเชื่อมพลาสติกและทำสี"),
              "severe": (5000, 12000, "แตกร้าวมาก ต้องเปลี่ยนกันชน/ชิ้นส่วน")},
    "glass_shatter": {"minor": (1500, 3000, "กระจกร้าว/กะเทาะจุดเล็ก ซ่อมเรซินได้"),
                      "moderate": (3000, 8000, "กระจกข้าง/หลังแตก ต้องเปลี่ยน"),
                      "severe": (8000, 25000, "กระจกบังลมหน้าแตก ต้องเปลี่ยนทั้งบาน")},
    "lamp_broken": {"minor": (800, 2000, "ฝาครอบไฟร้าวเล็กน้อย"),
                    "moderate": (2000, 6000, "โคมไฟแตก ต้องเปลี่ยนโคม"),
                    "severe": (6000, 20000, "ชุดไฟหน้า LED/โปรเจคเตอร์เสียหายทั้งชุด")},
}


def run(reset: bool = False):
    if reset:
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    db = SessionLocal()
    if db.scalar(select(m.User)):
        print("มีข้อมูลอยู่แล้ว (ใช้ --reset เพื่อล้าง)")
        return
    admin = m.User(name="ผู้ดูแลระบบ", email="admin@vris.local", password_hash=hash_password("admin1234"), role="admin")
    staff = m.User(name="สมชาย ตรวจรถ", email="staff@vris.local", password_hash=hash_password("staff1234"), role="staff")
    db.add_all([admin, staff])
    db.flush()
    db.add_all([m.Admin(user_id=admin.user_id), m.Staff(user_id=staff.user_id, employee_id="EMP0001")])

    db.add_all([
        m.Coverage(name="ไม่ซื้อความคุ้มครองเพิ่ม", type="none", excess=0, daily_price=0,
                   description="ผู้เช่ารับผิดชอบค่าเสียหายตามจริงทั้งหมด"),
        m.Coverage(name="CDW (มาตรฐาน)", type="cdw", excess=5000, daily_price=150,
                   description="ลดความรับผิดชอบส่วนแรก ผู้เช่าจ่ายไม่เกินค่า Excess 5,000 บาท/ครั้ง"),
        m.Coverage(name="SCDW (คุ้มครองสูงสุด)", type="scdw", excess=0, daily_price=350,
                   description="ไม่ต้องรับผิดชอบส่วนแรก (Excess 0 บาท) ตามเงื่อนไขประกันชั้น 1"),
    ])
    for t, levels in REFERENCES.items():
        for sev, (lo, hi, desc) in levels.items():
            db.add(m.DamageReference(damage_type=t, severity=sev, price_min=lo, price_max=hi, description=desc))

    cars = [("กข 1234 เชียงราย", "Toyota", "Yaris Ativ", 2023, "ขาว", 1200),
            ("1กพ 5678 กรุงเทพมหานคร", "Honda", "City", 2022, "เทา", 1300),
            ("ขค 9012 พะเยา", "Mazda", "2", 2024, "แดง", 1100),
            ("ฆง 3456 เชียงใหม่", "Toyota", "Corolla Cross", 2023, "ดำ", 1800)]
    vs = [m.Vehicle(license_plate=a, brand=b, model=c, year=d, color=e, daily_price=f) for a, b, c, d, e, f in cars]
    db.add_all(vs)
    custs = [m.Customer(name="วีรกร ทดสอบ", phone="0812345678", email="a@example.com", id_card="1100000000001", driver_license="DL-0001"),
             m.Customer(name="กฤตเมธ ทดสอบ", phone="0898765432", email="b@example.com", id_card="1100000000002", driver_license="DL-0002")]
    db.add_all(custs)
    db.flush()
    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    db.add_all([
        m.Rental(vehicle_id=vs[0].vehicle_id, customer_id=custs[0].customer_id, start_date=now + timedelta(hours=2),
                 end_date=now + timedelta(days=3), total_price=3600, access_token=secrets.token_urlsafe(24)),
        m.Rental(vehicle_id=vs[1].vehicle_id, customer_id=custs[1].customer_id, start_date=now + timedelta(hours=4),
                 end_date=now + timedelta(days=2), total_price=2400, access_token=secrets.token_urlsafe(24)),
    ])
    db.commit()
    print("Seed สำเร็จ\n  admin@vris.local / admin1234\n  staff@vris.local / staff1234\n"
          "  ก่อนเปิดให้คนอื่นใช้: python scripts/setup_accounts.py (ตั้งรหัสใหม่ + สร้างบัญชีผู้ทดสอบ)")


if __name__ == "__main__":
    run(reset="--reset" in sys.argv)
