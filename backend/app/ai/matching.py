"""IoU Matching: แยกความเสียหายเดิม (มีในภาพก่อนเช่า) กับความเสียหายใหม่"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ..config import settings
from .detector import Detection

# ประเภทที่ถือว่า "ใกล้เคียงกัน" (โมเดลอาจสับสนระหว่างกัน เช่น dent/scratch/crack)
_COMPATIBLE = {
    "scratch": {"scratch", "dent", "crack"},
    "dent": {"dent", "scratch", "crack"},
    "crack": {"crack", "scratch", "dent"},
    "glass_shatter": {"glass_shatter"},
    "lamp_broken": {"lamp_broken"},
}


def iou(a: tuple, b: tuple) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    iw = max(0.0, min(ax2, bx2) - max(ax1, bx1))
    ih = max(0.0, min(ay2, by2) - max(ay1, by1))
    inter = iw * ih
    union = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - inter
    return inter / union if union > 0 else 0.0


def _center_dist(a: tuple, b: tuple) -> float:
    return math.hypot((a[0] + a[2]) / 2 - (b[0] + b[2]) / 2, (a[1] + a[3]) / 2 - (b[1] + b[3]) / 2)


@dataclass
class MatchResult:
    post_index: int
    pre_index: int | None
    iou: float
    is_new: bool
    grew: bool = False  # รอยเดิมแต่ขยายใหญ่ขึ้นมาก


def match(pre: list[Detection], post: list[Detection], img_w: int, img_h: int,
          iou_thr: float | None = None, center_ratio: float | None = None) -> list[MatchResult]:
    """จับคู่แบบ greedy ตาม IoU สูงสุด (ภาพ post ต้องผ่าน alignment มาแล้ว)"""
    iou_thr = settings.MATCH_IOU_THRESHOLD if iou_thr is None else iou_thr
    center_ratio = settings.MATCH_CENTER_DIST if center_ratio is None else center_ratio
    diag = math.hypot(img_w, img_h)

    cands = []
    for j, q in enumerate(post):
        for i, p in enumerate(pre):
            if p.damage_type not in _COMPATIBLE.get(q.damage_type, {q.damage_type}):
                continue
            v = iou(p.xyxy, q.xyxy)
            d = _center_dist(p.xyxy, q.xyxy) / diag
            if v >= iou_thr or d <= center_ratio:
                cands.append((v - d, v, i, j))
    cands.sort(reverse=True)
    used_pre, used_post = set(), set()
    results: dict[int, MatchResult] = {}
    for _, v, i, j in cands:
        if i in used_pre or j in used_post:
            continue
        used_pre.add(i)
        used_post.add(j)
        grew = post[j].w * post[j].h > 2.0 * pre[i].w * pre[i].h
        results[j] = MatchResult(j, i, round(v, 3), is_new=grew, grew=grew)
    for j in range(len(post)):
        if j not in results:
            results[j] = MatchResult(j, None, 0.0, True)
    return [results[j] for j in range(len(post))]
