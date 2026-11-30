"""ตัวตรวจจับความเสียหาย (YOLOv8)

- ถ้ามีไฟล์โมเดล (models/best.pt) จะใช้ Ultralytics YOLOv8 จริง
  รองรับทั้งโมเดล detect และ segment (เช่น abdullahg7/cardd-yolov8s ที่เทรนบน CarDD)
  โดยแมปชื่อคลาสของโมเดลให้ตรง 5 ประเภทของโครงงานอัตโนมัติ และตัด tire_flat ทิ้ง
- ถ้าไม่มีโมเดล และ ALLOW_DEMO_DETECTOR=1 จะใช้ DemoDetector (Image Processing ล้วน)
  เพื่อให้ทดสอบ flow ทั้งระบบได้ก่อนมีโมเดล — ห้ามใช้ผลจากโหมดนี้ในการประเมินจริง
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from functools import lru_cache

import cv2
import numpy as np

from ..config import DAMAGE_TYPES, settings

log = logging.getLogger(__name__)

# แมปชื่อคลาสจาก dataset ต่าง ๆ -> ชื่อมาตรฐานของระบบ
_ALIASES = {
    "scratch": "scratch", "scratches": "scratch",
    "dent": "dent", "dents": "dent",
    "crack": "crack", "cracks": "crack",
    "glass_shatter": "glass_shatter", "glassshatter": "glass_shatter", "glass_crack": "glass_shatter",
    "glass_broken": "glass_shatter", "broken_glass": "glass_shatter",
    "lamp_broken": "lamp_broken", "lampbroken": "lamp_broken", "broken_lamp": "lamp_broken",
    "lamp_crack": "lamp_broken", "headlight_damage": "lamp_broken",
    # คลาสที่อยู่นอกขอบเขต -> None
    "tire_flat": None, "flat_tire": None, "tireflat": None,
}


def normalize_class(name: str) -> str | None:
    key = name.strip().lower().replace("-", "_").replace(" ", "_")
    if key in _ALIASES:
        return _ALIASES[key]
    return key if key in DAMAGE_TYPES else None


@dataclass
class Detection:
    damage_type: str
    x: float
    y: float
    w: float
    h: float
    confidence: float
    mask_area_px: float | None = None
    extra: dict = field(default_factory=dict)

    @property
    def xyxy(self) -> tuple[float, float, float, float]:
        return self.x, self.y, self.x + self.w, self.y + self.h


class YoloDetector:
    mode = "yolov8"

    def __init__(self, path: str):
        from ultralytics import YOLO  # import ช้า: โหลดเมื่อใช้จริง

        self.model = YOLO(path)
        self.names = {int(k): v for k, v in self.model.names.items()}
        self.class_map = {k: normalize_class(v) for k, v in self.names.items()}
        log.info("Loaded YOLO model %s classes=%s", path, self.names)

    def detect(self, img_bgr: np.ndarray) -> list[Detection]:
        res = self.model.predict(img_bgr, conf=settings.CONF_THRESHOLD, iou=settings.NMS_IOU,
                                 imgsz=settings.IMG_SIZE, verbose=False)[0]
        out: list[Detection] = []
        if res.boxes is None:
            return out
        boxes = res.boxes.xyxy.cpu().numpy()
        confs = res.boxes.conf.cpu().numpy()
        clss = res.boxes.cls.cpu().numpy().astype(int)
        masks = None
        if getattr(res, "masks", None) is not None and res.masks is not None:
            masks = res.masks.data.cpu().numpy()  # (n, h', w') ที่ความละเอียดของโมเดล
        H, W = img_bgr.shape[:2]
        for i, (b, c, k) in enumerate(zip(boxes, confs, clss)):
            t = self.class_map.get(int(k))
            if t is None:
                continue
            x1, y1, x2, y2 = [float(v) for v in b]
            area = None
            if masks is not None and i < len(masks):
                m = masks[i]
                area = float(m.sum()) * (W * H) / (m.shape[0] * m.shape[1])
            out.append(Detection(t, x1, y1, x2 - x1, y2 - y1, float(c), area))
        return out


class DemoDetector:
    """ตัวตรวจจับสาธิต (ไม่ใช่ AI): หา 'รอยผิดปกติ' จากขอบและความต่างสีเฉพาะจุด
    ใช้เพื่อทดสอบระบบตั้งแต่ต้นจนจบเท่านั้น"""

    mode = "demo"

    def detect(self, img_bgr: np.ndarray) -> list[Detection]:
        H, W = img_bgr.shape[:2]
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (0, 0), 9)
        diff = cv2.absdiff(gray, blur)
        _, th = cv2.threshold(diff, 40, 255, cv2.THRESH_BINARY)
        th = cv2.morphologyEx(th, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        n, _, stats, _ = cv2.connectedComponentsWithStats(th)
        out: list[Detection] = []
        min_area = 0.0004 * W * H
        for i in range(1, n):
            x, y, w, h, a = stats[i]
            if a < min_area or w > 0.5 * W or h > 0.5 * H:
                continue
            ratio = max(w, h) / max(1, min(w, h))
            kind = "scratch" if ratio > 3.5 else "dent"
            conf = float(min(0.95, 0.45 + a / (W * H) * 40))
            out.append(Detection(kind, float(x), float(y), float(w), float(h), round(conf, 3), float(a)))
        out.sort(key=lambda d: -d.confidence)
        return out[:15]


@lru_cache(maxsize=1)
def get_detector():
    p = settings.MODEL_PATH
    if p.exists():
        try:
            return YoloDetector(str(p))
        except Exception as e:  # pragma: no cover
            log.exception("โหลดโมเดลไม่สำเร็จ: %s", e)
            if not settings.ALLOW_DEMO_DETECTOR:
                raise
    if not settings.ALLOW_DEMO_DETECTOR:
        raise RuntimeError(f"ไม่พบไฟล์โมเดล {p} — รัน python scripts/download_model.py ก่อน")
    log.warning("ไม่พบโมเดล %s -> ใช้ DemoDetector", p)
    return DemoDetector()
