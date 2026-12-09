"""เทสการตรวจสอบ input ตอนอัปโหลดภาพ + การผนวกผลตรวจมุมภาพ (framing) เข้ากับ pipeline จริง
ผ่าน endpoint จริง (ของเดิมมีแต่ unit test ของ framing.evaluate() เพียวๆ ไม่เคยเทส integration)

    cd backend && pytest -q
"""
import cv2
import numpy as np
from fastapi.testclient import TestClient

from app.ai import framing
from app.config import ANGLE_CODES
from app.main import app
from app.services import pipeline
from scripts.seed import run as seed

c = TestClient(app)


def _staff_headers() -> dict:
    tok = c.post("/api/auth/login", json={"email": "staff@vris.local", "password": "staff1234"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def _first_rental_id(H: dict) -> int:
    return c.get("/api/staff/jobs", headers=H).json()["items"][0]["rental_id"]


def _jpg() -> bytes:
    img = np.full((720, 960, 3), 200, np.uint8)
    return cv2.imencode(".jpg", img)[1].tobytes()


def test_upload_rejects_invalid_angle():
    seed(reset=True)
    H = _staff_headers()
    rid = _first_rental_id(H)
    r = c.post(f"/api/rentals/{rid}/images", headers=H, data={"phase": "pre", "angle": "not_a_real_angle"},
               files={"file": ("x.jpg", _jpg(), "image/jpeg")})
    assert r.status_code == 400


def test_upload_rejects_invalid_phase():
    seed(reset=True)
    H = _staff_headers()
    rid = _first_rental_id(H)
    r = c.post(f"/api/rentals/{rid}/images", headers=H, data={"phase": "midway", "angle": ANGLE_CODES[0]},
               files={"file": ("x.jpg", _jpg(), "image/jpeg")})
    assert r.status_code == 400


def test_framing_warning_reaches_upload_response(monkeypatch):
    """จำลองผล YOLO framing ด้วย monkeypatch (ไม่ต้องพึ่งอินเทอร์เน็ต/โมเดลจริงที่ปิดไว้ทั้ง suite)
    เพื่อยืนยันว่า pipeline.ingest_image ผนวกคำเตือนมุมภาพเข้า quality_note จริงตอนอัปโหลด"""
    seed(reset=True)
    H = _staff_headers()
    rid = _first_rental_id(H)
    fake = framing.FramingResult(False, ["รถเล็กเกินไป ให้เดินเข้าใกล้จนรถพอดีกรอบ"])
    monkeypatch.setattr(pipeline.framing, "check", lambda angle, img: fake)
    r = c.post(f"/api/rentals/{rid}/images", headers=H, data={"phase": "pre", "angle": ANGLE_CODES[0]},
               files={"file": ("x.jpg", _jpg(), "image/jpeg")})
    assert r.status_code == 200, r.text
    assert "รถเล็กเกินไป" in r.json()["quality_note"]


def test_duplicate_angle_image_flagged():
    """อัปโหลดภาพเดิมซ้ำเข้าสองมุมที่ต่างกัน (เช่น ลืมเปลี่ยนตำแหน่งแล้วถ่าย/อัปโหลดซ้ำ) ต้องมี quality_note เตือน"""
    seed(reset=True)
    H = _staff_headers()
    rid = _first_rental_id(H)
    same_photo = _jpg()
    r1 = c.post(f"/api/rentals/{rid}/images", headers=H, data={"phase": "pre", "angle": ANGLE_CODES[0]},
                files={"file": ("a.jpg", same_photo, "image/jpeg")})
    assert r1.status_code == 200, r1.text
    r2 = c.post(f"/api/rentals/{rid}/images", headers=H, data={"phase": "pre", "angle": ANGLE_CODES[1]},
                files={"file": ("b.jpg", same_photo, "image/jpeg")})
    assert r2.status_code == 200, r2.text
    assert "เหมือนกับภาพมุม" in r2.json()["quality_note"]
