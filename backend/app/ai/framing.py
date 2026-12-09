"""ตรวจว่าภาพถ่ายตรงกับมุมที่กำหนดหรือไม่ (กันถ่ายผิดจุด)

ใช้ YOLOv8n ที่เทรนบน COCO (ultralytics ดาวน์โหลด yolov8n.pt ให้อัตโนมัติครั้งแรก ~6MB)
หาตัวรถ (car/truck/bus) แล้วตรวจ:
  1. มีรถอยู่ในภาพหรือไม่
  2. รถใหญ่พอ (ความกว้างกรอบรถ >= 45% ของภาพ) และไม่ล้นกรอบ
  3. รถอยู่ค่อนกลางภาพ
  4. สัดส่วนกว้าง/สูงของรถสอดคล้องกับมุม: ด้านข้างจะยาว (> ~1.8), หน้า/หลังจะแคบ (< ~2.2)
ผลเป็น "คำเตือน" ให้พนักงานถ่ายซ้ำ ไม่ใช่การบล็อก — ถ้าโหลดโมเดลไม่ได้จะข้ามการตรวจ
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import lru_cache

import cv2
import numpy as np

from ..config import settings

log = logging.getLogger(__name__)
VEHICLE_CLASSES = {2: "car", 5: "bus", 7: "truck"}
SIDE = {"left", "right"}
FRONT_REAR = {"front", "rear"}
FRONT_ANGLES = {"front", "front_left", "front_right"}
REAR_ANGLES = {"rear", "rear_left", "rear_right"}
# เกณฑ์สัดส่วนพื้นที่ "สีแดงจัด" ในกรอบรถ (ไฟท้าย/เลนส์ไฟท้ายมักมีสีแดง ส่วนไฟหน้ามักใส/ขาว)
# เป็นเกณฑ์หยาบ ใช้เตือนเท่านั้น ไม่บล็อก — รถสีแดงอาจชนเกณฑ์ฝั่งหน้าได้ ให้พนักงานตัดสินใจเอง
REAR_REDNESS_MIN = {"rear": 0.02, "rear_left": 0.01, "rear_right": 0.01}
FRONT_REDNESS_MAX = {"front": 0.07, "front_left": 0.10, "front_right": 0.10}


@dataclass
class FramingResult:
    ok: bool
    notes: list[str]
    car_box: tuple[float, float, float, float] | None = None
    aspect: float | None = None
    coverage: float | None = None


@lru_cache(maxsize=1)
def _model():
    if not settings.FRAMING_CHECK:
        return None
    try:
        from ultralytics import YOLO

        return YOLO(settings.FRAMING_MODEL)
    except Exception as e:  # ไม่มี ultralytics / ดาวน์โหลดไม่ได้ -> ข้ามการตรวจ
        log.warning("ข้ามการตรวจมุมภาพ (โหลด %s ไม่ได้): %s", settings.FRAMING_MODEL, e)
        return None


def _redness_ratio(crop_bgr: np.ndarray) -> float:
    """สัดส่วนพิกเซลที่เป็นสีแดงจัด (โทนไฟท้าย) ในภาพตัดเฉพาะกรอบรถ"""
    if crop_bgr.size == 0:
        return 0.0
    hsv = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    mask = ((h <= 8) | (h >= 172)) & (s > 90) & (v > 50)
    return float(mask.mean())


def evaluate(angle: str, box: tuple[float, float, float, float] | None, W: int, H: int,
             redness: float | None = None) -> FramingResult:
    """ตรวจกฎจากกรอบรถ (แยกออกมาเพื่อทดสอบได้โดยไม่ต้องมีโมเดล)
    redness: สัดส่วนพื้นที่สีแดงจัดในกรอบรถ (ส่งมาจาก check() เมื่อมีภาพจริง) ใช้แยกหน้า/หลังที่สัดส่วนรถคล้ายกัน"""
    notes: list[str] = []
    if H > W * 1.05:
        notes.append("ควรถือกล้องแนวนอน")
    if box is None:
        return FramingResult(False, notes + ["ไม่พบตัวรถในภาพ"])
    x1, y1, x2, y2 = box
    bw, bh = x2 - x1, y2 - y1
    aspect = bw / max(1.0, bh)
    coverage = bw / W
    m = 0.01 * W
    touches = sum([x1 <= m, x2 >= W - m, y1 <= m, y2 >= H - m])
    if coverage < 0.45:
        notes.append("รถเล็กเกินไป ให้เดินเข้าใกล้จนรถพอดีกรอบ")
    elif touches >= 3 or (x1 <= m and x2 >= W - m and bh > 0.95 * H):
        notes.append("รถล้นกรอบ ให้ถอยออกเล็กน้อย")
    cx = (x1 + x2) / 2 / W
    if abs(cx - 0.5) > 0.22:
        notes.append("รถไม่อยู่กลางภาพ")
    if angle in SIDE and aspect < 1.8:
        notes.append("ภาพดูเหมือนถ่ายจากหน้า/หลังรถ ไม่ใช่ด้านข้าง")
    elif angle in FRONT_REAR and aspect > 2.2:
        notes.append("ภาพดูเหมือนถ่ายจากด้านข้าง ไม่ใช่หน้า/หลังรถ")
    elif angle not in SIDE | FRONT_REAR and aspect < 1.2:
        notes.append("มุมเฉียงไม่พอ ควรเห็นทั้งหน้า/หลังและด้านข้าง")
    if redness is not None:
        if angle in REAR_ANGLES and redness < REAR_REDNESS_MIN[angle]:
            notes.append("ไม่พบสีแดงของไฟท้ายในกรอบรถ ภาพนี้อาจเป็นด้านหน้าแทนที่จะเป็นด้านหลัง")
        elif angle in FRONT_ANGLES and redness > FRONT_REDNESS_MAX[angle]:
            notes.append("พบพื้นที่สีแดงคล้ายไฟท้ายมากในกรอบรถ ภาพนี้อาจเป็นด้านหลังแทนที่จะเป็นด้านหน้า")
    return FramingResult(not notes, notes, box, round(aspect, 2), round(coverage, 2))


def check(angle: str, img_bgr: np.ndarray) -> FramingResult | None:
    mdl = _model()
    if mdl is None:
        return None
    H, W = img_bgr.shape[:2]
    try:
        res = mdl.predict(img_bgr, conf=0.35, imgsz=640, classes=list(VEHICLE_CLASSES), verbose=False)[0]
    except Exception as e:  # pragma: no cover
        log.warning("framing check error: %s", e)
        return None
    box = None
    redness = None
    if res.boxes is not None and len(res.boxes):
        xyxy = res.boxes.xyxy.cpu().numpy()
        areas = (xyxy[:, 2] - xyxy[:, 0]) * (xyxy[:, 3] - xyxy[:, 1])
        box = tuple(float(v) for v in xyxy[int(areas.argmax())])
        x1 = int(max(0, min(box[0], W)))
        y1 = int(max(0, min(box[1], H)))
        x2 = int(max(0, min(box[2], W)))
        y2 = int(max(0, min(box[3], H)))
        redness = _redness_ratio(img_bgr[y1:y2, x1:x2])
    return evaluate(angle, box, W, H, redness)
