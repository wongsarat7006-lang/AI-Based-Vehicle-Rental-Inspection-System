"""วัดขนาดรอย (มม.) และจัดระดับความรุนแรงตามเกณฑ์ (rule-based)

การแปลงพิกเซลเป็นมิลลิเมตร: ระบบถ่ายภาพบังคับระยะด้วย Ghost Overlay
ทำให้ความกว้างของภาพแต่ละมุมครอบคลุมประมาณ VIEW_WIDTH_MM ของตัวรถ
=> mm_per_px = VIEW_WIDTH_MM / image_width  (ปรับค่าได้ใน .env)
"""
from __future__ import annotations

import math

from ..config import settings

# เกณฑ์ (มม.) : (ขอบบนของ minor, ขอบบนของ moderate) ; เกินกว่านี้ = severe
THRESHOLDS = {
    "scratch": ("length", 100, 300),       # ความยาวรอยขีดข่วน
    "dent": ("diameter", 50, 150),         # เส้นผ่านศูนย์กลางรอยบุบ
    "crack": ("length", 50, 150),          # ความยาวรอยร้าว
    "glass_shatter": ("diameter", 30, 120),
    "lamp_broken": ("diameter", 40, 120),
}


def mm_per_px(img_w: int) -> float:
    return settings.VIEW_WIDTH_MM / max(1, img_w)


def measure(w_px: float, h_px: float, img_w: int) -> tuple[float, float]:
    k = mm_per_px(img_w)
    return round(w_px * k, 1), round(h_px * k, 1)


def key_size(damage_type: str, w_mm: float, h_mm: float) -> float:
    metric = THRESHOLDS.get(damage_type, ("diameter", 0, 0))[0]
    if metric == "length":
        return math.hypot(w_mm, h_mm) if min(w_mm, h_mm) > 0.25 * max(w_mm, h_mm) else max(w_mm, h_mm)
    return (w_mm + h_mm) / 2


def classify(damage_type: str, w_mm: float, h_mm: float) -> tuple[str, float]:
    """คืน (severity, ขนาดหลักเป็นมม.)"""
    size = key_size(damage_type, w_mm, h_mm)
    _, a, b = THRESHOLDS.get(damage_type, ("diameter", 50, 150))
    if size < a:
        sev = "minor"
    elif size < b:
        sev = "moderate"
    else:
        sev = "severe"
    return sev, round(size, 1)


def describe(damage_type: str, w_mm: float, h_mm: float) -> str:
    metric = THRESHOLDS.get(damage_type, ("diameter",))[0]
    size = key_size(damage_type, w_mm, h_mm)
    if metric == "length":
        return f"ยาวประมาณ {size:.0f} มม."
    return f"ขนาดประมาณ Ø {size:.0f} มม. ({w_mm:.0f}×{h_mm:.0f} มม.)"
