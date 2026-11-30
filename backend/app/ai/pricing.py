"""ประเมินค่าเสียหายและจำนวนเงินที่แนะนำให้ผู้เช่ารับผิดชอบ

ราคาต่อจุด = price_min + (price_max - price_min) * position
  position = ตำแหน่งของขนาดรอยภายในช่วงระดับความรุนแรงนั้น (0–1)
ยอดที่ผู้เช่ารับผิดชอบ (ตามหน้าจอ 3.11 หลัก MIN):
  - ไม่มีความคุ้มครอง      : ยอดเสียหายรวมทั้งหมด
  - มีความคุ้มครอง (CDW/SCDW): MIN(ยอดเสียหายรวม, ค่า Excess)
แล้วกระจายยอดกลับไปยังแต่ละรายการตามสัดส่วน เพื่อเก็บใน damage_assessments
ผลนี้เป็น "ข้อเสนอแนะ" — พนักงานปรับแก้ได้ก่อนยืนยัน (ไม่ใช่การพิจารณาสินไหม)
"""
from __future__ import annotations

from dataclasses import dataclass

from .severity import THRESHOLDS


def item_cost(price_min: float, price_max: float, damage_type: str, severity: str, size_mm: float) -> float:
    _, a, b = THRESHOLDS.get(damage_type, ("diameter", 50, 150))
    lo, hi = {"minor": (0, a), "moderate": (a, b), "severe": (b, b * 2)}.get(severity, (0, b))
    pos = 0.5 if hi <= lo else min(1.0, max(0.0, (size_mm - lo) / (hi - lo)))
    return round(float(price_min) + (float(price_max) - float(price_min)) * pos, -1)  # ปัดหลักสิบ


@dataclass
class Liability:
    total_damage: float
    customer_pays: float
    covered: float
    rule: str
    steps: list[str]


def liability(costs: list[float], coverage_type: str | None, excess: float | None, coverage_name: str = "") -> Liability:
    total = round(sum(costs), 2)
    steps = [f"ยอดค่าเสียหายรวม = {total:,.2f} บาท"]
    if not coverage_type or coverage_type == "none":
        steps.append("ไม่มีความคุ้มครอง → ผู้เช่ารับผิดชอบเต็มจำนวน")
        return Liability(total, total, 0.0, "no_coverage", steps)
    ex = float(excess or 0)
    pay = round(min(total, ex), 2)
    steps.append(f"ความคุ้มครอง {coverage_name or coverage_type.upper()} ค่า Excess = {ex:,.2f} บาท")
    steps.append(f"ผู้เช่ารับผิดชอบ = MIN({total:,.2f}, {ex:,.2f}) = {pay:,.2f} บาท")
    return Liability(total, pay, round(total - pay, 2), "min_excess", steps)


def allocate(costs: list[float], customer_pays: float) -> list[float]:
    total = sum(costs)
    if total <= 0:
        return [0.0 for _ in costs]
    parts = [round(c / total * customer_pays, 2) for c in costs]
    if parts:
        parts[-1] = round(customer_pays - sum(parts[:-1]), 2)
    return parts
