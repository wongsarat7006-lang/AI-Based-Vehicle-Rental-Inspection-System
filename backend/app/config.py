"""การตั้งค่าระบบ (อ่านจาก environment variables / ไฟล์ .env)"""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    env = BASE_DIR / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()


class Settings:
    # ฐานข้อมูล: ค่าเริ่มต้นเป็น SQLite เพื่อให้รันได้ทันที
    # ใช้ Supabase/PostgreSQL ได้โดยตั้ง DATABASE_URL=postgresql+psycopg://user:pass@host:5432/postgres
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'vris.db'}")

    # ที่เก็บไฟล์ภาพ/รายงาน: "local" หรือ "supabase"
    STORAGE_BACKEND: str = os.getenv("STORAGE_BACKEND", "local")
    STORAGE_DIR: Path = Path(os.getenv("STORAGE_DIR", str(BASE_DIR / "storage")))
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_SERVICE_KEY: str = os.getenv("SUPABASE_SERVICE_KEY", "")
    SUPABASE_BUCKET: str = os.getenv("SUPABASE_BUCKET", "inspections")

    # ค่าว่าง (ค่าเริ่มต้น) = ส่ง URL แบบ relative (/files/..., /api/..., /c/...) ให้ฝั่งเว็บ/แอปต่อกับโดเมนที่ใช้อยู่เอง
    # เว็บ Next.js ส่งต่อ /api และ /files ไปที่ backend ให้ จึงใช้ลิงก์เดียว (เช่น Cloudflare Tunnel) ได้ทั้งระบบ
    PUBLIC_BASE_URL: str = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
    WEB_BASE_URL: str = os.getenv("WEB_BASE_URL", "").rstrip("/")

    JWT_SECRET: str = os.getenv("JWT_SECRET", "change-me-in-production")
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "720"))

    # โมเดล AI
    MODEL_PATH: Path = Path(os.getenv("MODEL_PATH", str(BASE_DIR / "models" / "best.pt")))
    # ถ้าไม่มีไฟล์โมเดล ระบบจะใช้ "demo detector" เพื่อให้ทดสอบ flow ทั้งระบบได้
    ALLOW_DEMO_DETECTOR: bool = os.getenv("ALLOW_DEMO_DETECTOR", "1") == "1"
    CONF_THRESHOLD: float = float(os.getenv("CONF_THRESHOLD", "0.30"))
    NMS_IOU: float = float(os.getenv("NMS_IOU", "0.45"))
    IMG_SIZE: int = int(os.getenv("IMG_SIZE", "640"))

    # ตรวจว่าภาพตรงมุมที่กำหนด (YOLOv8n COCO หาตัวรถ) — ตั้ง 0 เพื่อปิด
    FRAMING_CHECK: bool = os.getenv("FRAMING_CHECK", "1") == "1"
    FRAMING_MODEL: str = os.getenv("FRAMING_MODEL", "yolov8n.pt")

    # การจับคู่ความเสียหายก่อน-หลัง
    MATCH_IOU_THRESHOLD: float = float(os.getenv("MATCH_IOU_THRESHOLD", "0.30"))
    MATCH_CENTER_DIST: float = float(os.getenv("MATCH_CENTER_DIST", "0.06"))  # สัดส่วนของเส้นทแยงภาพ

    # การแปลงพิกเซล -> มิลลิเมตร: ระยะถ่ายมาตรฐานที่ Ghost Overlay บังคับ
    # ทำให้ความกว้างภาพครอบคลุมประมาณ VIEW_WIDTH_MM ของรถในแต่ละมุม
    VIEW_WIDTH_MM: float = float(os.getenv("VIEW_WIDTH_MM", "2400"))

    # ราคาความคุ้มครอง (บาท/วัน) ให้ลูกค้าเลือกซื้อตอนรับรถ
    CURRENCY: str = "THB"


settings = Settings()
settings.STORAGE_DIR.mkdir(parents=True, exist_ok=True)

# 8 จุดถ่ายภาพมาตรฐานรอบคัน (ตามหน้าจอ 3.7/3.8) + ภาพหน้าปัด (ไม่ส่งตรวจ AI)
STANDARD_ANGLES: list[dict] = [
    {"code": "front", "label": "ด้านหน้า", "required": True},
    {"code": "front_left", "label": "มุมหน้าซ้าย", "required": True},
    {"code": "left", "label": "ด้านซ้าย", "required": True},
    {"code": "rear_left", "label": "มุมหลังซ้าย", "required": True},
    {"code": "rear", "label": "ด้านหลัง", "required": True},
    {"code": "rear_right", "label": "มุมหลังขวา", "required": True},
    {"code": "right", "label": "ด้านขวา", "required": True},
    {"code": "front_right", "label": "มุมหน้าขวา", "required": True},
]
ANGLE_CODES = [a["code"] for a in STANDARD_ANGLES]

# 5 ประเภทความเสียหายตามขอบเขต (ตัดยาง/ล้อออกตามข้อเสนอแนะกรรมการ)
DAMAGE_TYPES: dict[str, str] = {
    "scratch": "รอยขีดข่วน",
    "dent": "รอยบุบ",
    "crack": "รอยแตกร้าว",
    "glass_shatter": "กระจกแตก",
    "lamp_broken": "ไฟแตก",
}
SEVERITIES: dict[str, str] = {"minor": "เล็กน้อย", "moderate": "ปานกลาง", "severe": "รุนแรง"}
