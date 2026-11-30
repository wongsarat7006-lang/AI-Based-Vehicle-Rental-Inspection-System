"""แผนผังรถมองจากด้านบน (top view): แปลงตำแหน่งรอยบนภาพแต่ละมุม -> พิกัดบนแผนผัง

ระบบพิกัดแผนผัง: viewBox 0 0 200 360, หน้ารถอยู่ด้านบน, ด้านซ้ายของรถอยู่ซ้ายของแผนผัง
ตัวรถอยู่ในกรอบ x 40–160, y 20–340

fx = ตำแหน่งแนวนอนของจุดกึ่งกลางรอยบนภาพ (0 = ขอบซ้ายภาพ, 1 = ขอบขวาภาพ)
- ด้านหน้า (ยืนหน้ารถมองเข้าหารถ): ซ้ายภาพ = ด้านขวาของรถ
- ด้านหลัง: ซ้ายภาพ = ด้านซ้ายของรถ
- ด้านซ้าย: ซ้ายภาพ = หน้ารถ
- ด้านขวา: ซ้ายภาพ = ท้ายรถ
"""
from __future__ import annotations

W, H = 200, 360
X0, X1, Y0, Y1 = 40, 160, 20, 340


def position(angle: str, fx: float, fy: float = 0.5) -> tuple[float, float]:
    fx = min(1.0, max(0.0, fx))
    fy = min(1.0, max(0.0, fy))
    span_x = X1 - X0 - 20
    span_y = Y1 - Y0 - 60
    if angle == "front":
        return X1 - 10 - fx * span_x, Y0 + 4 + fy * 22
    if angle == "rear":
        return X0 + 10 + fx * span_x, Y1 - 4 - fy * 22
    if angle == "left":
        return X0 + 2 + fy * 10, Y0 + 30 + fx * span_y
    if angle == "right":
        return X1 - 2 - fy * 10, Y1 - 30 - fx * span_y
    corners = {
        "front_left": (X0 + 6 + fx * 22, Y0 + 12 + fy * 26),
        "front_right": (X1 - 28 + fx * 22, Y0 + 12 + fy * 26),
        "rear_left": (X0 + 6 + fx * 22, Y1 - 38 + fy * 26),
        "rear_right": (X1 - 28 + fx * 22, Y1 - 38 + fy * 26),
    }
    return corners.get(angle, (W / 2, H / 2))


def marker(det, angle: str, img_w: int | None, img_h: int | None, **extra) -> dict:
    w, h = img_w or 1, img_h or 1
    cx = (det.bbox_x + det.bbox_width / 2) / w
    cy = (det.bbox_y + det.bbox_height / 2) / h
    x, y = position(angle, cx, cy)
    return {"x": round(x, 1), "y": round(y, 1), "angle": angle, "damage_type": det.damage_type, **extra}
