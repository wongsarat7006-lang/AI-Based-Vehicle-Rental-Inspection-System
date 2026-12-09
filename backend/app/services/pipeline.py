"""กระบวนการหลัก: Image Alignment + YOLOv8 Detection + IoU Matching + ประเมินราคา"""
from __future__ import annotations

import cv2
import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..ai import pricing, severity
from ..ai import framing
from ..ai.alignment import align, image_quality
from ..ai.detector import Detection, get_detector
from ..ai.matching import match
from ..config import DAMAGE_TYPES, SEVERITIES, STANDARD_ANGLES
from . import storage

COLORS = {"scratch": (0, 165, 255), "dent": (255, 128, 0), "crack": (0, 215, 255),
          "glass_shatter": (255, 0, 200), "lamp_broken": (0, 0, 255)}

_ANGLE_LABELS = {a["code"]: a["label"] for a in STANDARD_ANGLES}
_DUP_DIFF_THRESHOLD = 6.0  # ค่าเฉลี่ยผลต่างพิกเซล (0-255) ของภาพย่อ 32x32 ระดับเทา ต่ำกว่านี้ถือว่าเป็นภาพเดิม


def detector_mode() -> str:
    return get_detector().mode


def _downsample_gray(img: np.ndarray) -> np.ndarray:
    return cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32)


def _find_duplicate_angle(rental: m.Rental, phase: str, angle: str, img: np.ndarray) -> str | None:
    """เทียบภาพที่เพิ่งถ่ายกับภาพมุมอื่นที่มีอยู่แล้วในรอบตรวจเดียวกัน กันกรณีถ่ายมุมเดิมซ้ำแล้วใส่ผิดมุม
    (เช่น ถ่ายหน้ารถค้างไว้ แล้วอัปโหลดภาพเดิมซ้ำเข้าช่องท้ายรถ)"""
    new_small = _downsample_gray(img)
    for other in rental.images:
        if other.inspection_type != phase or other.image_type != "original" or other.angle == angle:
            continue
        try:
            other_small = _downsample_gray(storage.load_image(other.image_url))
        except Exception:
            continue
        if float(np.abs(new_small - other_small).mean()) < _DUP_DIFF_THRESHOLD:
            return other.angle
    return None


# ---------- ขั้นที่ 1: รับภาพแต่ละมุม ----------
def ingest_image(db: Session, rental: m.Rental, phase: str, angle: str, data: bytes,
                 staff_id: int | None) -> m.InspectionImage:
    """บันทึกภาพ + ตรวจคุณภาพ + ตรวจจับความเสียหาย (ภาพเดิมของมุมเดียวกันจะถูกแทนที่)"""
    img = storage.decode_upload(data)
    old = db.scalars(select(m.InspectionImage).where(
        m.InspectionImage.rental_id == rental.rental_id, m.InspectionImage.inspection_type == phase,
        m.InspectionImage.angle == angle)).all()
    for o in old:
        db.delete(o)
    db.flush()

    q, note = image_quality(img)
    if angle != "dashboard":  # ตรวจว่าถ่ายตรงมุมที่กำหนด
        fr = framing.check(angle, img)
        if fr is not None and not fr.ok:
            note = ", ".join([n for n in [note, *fr.notes] if n])
            q = round(q * 0.6, 3)
        dup_angle = _find_duplicate_angle(rental, phase, angle, img)
        if dup_angle:
            dup_label = _ANGLE_LABELS.get(dup_angle, dup_angle)
            note = ", ".join([n for n in [note, f"ภาพนี้เหมือนกับภาพมุม{dup_label}ที่ถ่ายไว้แล้วมาก ตรวจสอบว่าถ่ายผิดมุมหรือถ่ายซ้ำหรือไม่"] if n])
            q = round(q * 0.5, 3)
    url = storage.save_image(img, f"rentals/{rental.rental_id}/{phase}")
    rec = m.InspectionImage(rental_id=rental.rental_id, staff_id=staff_id, inspection_type=phase,
                            image_url=url, image_type="original", angle=angle, quality_score=q,
                            quality_note=note, width=img.shape[1], height=img.shape[0])
    db.add(rec)
    db.flush()

    if phase == "pre":
        # ภาพก่อนเช่า: ตรวจจับทันทีเพื่อบันทึกเป็น baseline
        _store_detections(db, rec, img, get_detector().detect(img))
    return rec


def _store_detections(db: Session, rec: m.InspectionImage, img: np.ndarray, dets: list[Detection]):
    W = img.shape[1]
    out = []
    for d in dets:
        wmm, hmm = severity.measure(d.w, d.h, W)
        row = m.DamageDetection(image_id=rec.image_id, damage_type=d.damage_type, bbox_x=d.x, bbox_y=d.y,
                                bbox_width=d.w, bbox_height=d.h, confidence=round(d.confidence, 4),
                                width_mm=wmm, height_mm=hmm)
        db.add(row)
        out.append(row)
    db.flush()
    return out


def _as_det(r: m.DamageDetection) -> Detection:
    return Detection(r.damage_type, r.bbox_x, r.bbox_y, r.bbox_width, r.bbox_height, r.confidence)


def annotate(img: np.ndarray, rows: list[tuple[m.DamageDetection, bool | None]]) -> np.ndarray:
    out = img.copy()
    t = max(2, img.shape[1] // 400)
    for r, is_new in rows:
        color = (0, 0, 255) if is_new else (COLORS.get(r.damage_type, (0, 255, 0)) if is_new is None else (160, 160, 160))
        x, y, w, h = int(r.bbox_x), int(r.bbox_y), int(r.bbox_width), int(r.bbox_height)
        cv2.rectangle(out, (x, y), (x + w, y + h), color, t)
        label = f"{r.damage_type} {r.confidence:.2f}" + (" NEW" if is_new else "")
        cv2.putText(out, label, (x, max(15, y - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5 * t / 2 + 0.3, color, max(1, t - 1))
    return out


# ---------- ขั้นที่ 2: เปรียบเทียบหลังคืนรถ ----------
def run_comparison(db: Session, rental: m.Rental) -> dict:
    """จัดตำแหน่งภาพ post ให้ตรง pre แล้วตรวจจับ + จับคู่ + สร้างผลเปรียบเทียบและการประเมิน"""
    det = get_detector()
    # ล้างผลเก่า (กรณีกดประมวลผลซ้ำ) — เก็บรายการที่พนักงานเพิ่มเองไว้ใส่คืนหลังประมวลผล
    manual = []
    for c in db.scalars(select(m.DamageComparison).where(m.DamageComparison.rental_id == rental.rental_id)).all():
        d = c.post_detection
        if d is not None and d.source == "staff":
            manual.append({"angle": c.angle, "damage_type": c.damage_type, "severity": c.severity,
                           "description": c.description, "is_new": c.is_new_damage,
                           "bbox": (d.bbox_x, d.bbox_y, d.bbox_width, d.bbox_height)})
        db.delete(c)
    db.flush()
    # ลบ annotated ก่อน aligned เพราะ annotated อ้างถึง aligned ผ่าน parent_image_id (FK)
    for kind in ("annotated", "aligned"):
        for im in db.scalars(select(m.InspectionImage).where(
                m.InspectionImage.rental_id == rental.rental_id, m.InspectionImage.inspection_type == "post",
                m.InspectionImage.image_type == kind)).all():
            db.delete(im)
        db.flush()

    pre_imgs = {i.angle: i for i in rental.images if i.inspection_type == "pre" and i.image_type == "original"}
    post_imgs = {i.angle: i for i in rental.images if i.inspection_type == "post" and i.image_type == "original"}
    summary = {"angles": [], "new_count": 0, "existing_count": 0, "detector": det.mode}

    for angle, post in post_imgs.items():
        post_img = storage.load_image(post.image_url)
        pre = pre_imgs.get(angle)
        if pre is not None:
            pre_img = storage.load_image(pre.image_url)
            ar = align(pre_img, post_img)
            work, align_score, method = ar.aligned, ar.score, ar.method
        else:
            pre_img, work, align_score, method = None, post_img, None, "no_reference"

        aligned_rec = m.InspectionImage(
            rental_id=rental.rental_id, staff_id=post.staff_id, inspection_type="post",
            image_url=storage.save_image(work, f"rentals/{rental.rental_id}/aligned"), image_type="aligned",
            angle=angle, width=work.shape[1], height=work.shape[0], parent_image_id=post.image_id,
            alignment_score=align_score, quality_score=post.quality_score)
        db.add(aligned_rec)
        db.flush()
        post.alignment_score = align_score

        post_rows = _store_detections(db, aligned_rec, work, det.detect(work))
        pre_rows = [d for d in (pre.detections if pre else []) if not d.is_rejected]
        H, W = work.shape[:2]
        results = match([_as_det(r) for r in pre_rows], [_as_det(r) for r in post_rows], W, H)

        drawn = []
        for res in results:
            prow = post_rows[res.post_index]
            sev, size = severity.classify(prow.damage_type, prow.width_mm or 0, prow.height_mm or 0)
            desc = f"{DAMAGE_TYPES.get(prow.damage_type, prow.damage_type)} {severity.describe(prow.damage_type, prow.width_mm or 0, prow.height_mm or 0)}"
            if res.grew:
                desc += " (รอยเดิมขยายใหญ่ขึ้น)"
            elif not res.is_new:
                desc += " (มีอยู่ก่อนเช่า)"
            comp = m.DamageComparison(
                rental_id=rental.rental_id, pre_detection_id=pre_rows[res.pre_index].detection_id if res.pre_index is not None else None,
                post_detection_id=prow.detection_id, is_new_damage=res.is_new, damage_type=prow.damage_type,
                severity=sev, description=desc, angle=angle, iou=res.iou)
            db.add(comp)
            drawn.append((prow, res.is_new))
            summary["new_count" if res.is_new else "existing_count"] += 1
        db.flush()

        ann = m.InspectionImage(
            rental_id=rental.rental_id, staff_id=post.staff_id, inspection_type="post",
            image_url=storage.save_image(annotate(work, drawn), f"rentals/{rental.rental_id}/annotated"),
            image_type="annotated", angle=angle, width=W, height=H, parent_image_id=aligned_rec.image_id)
        db.add(ann)
        summary["angles"].append({"angle": angle, "alignment": method, "alignment_score": align_score,
                                  "detections": len(post_rows), "new": sum(1 for r in results if r.is_new)})

        # ใส่รายการที่พนักงานเพิ่มไว้คืน (ภาพ aligned ถูกสร้างใหม่ แต่พิกัดยังอ้างอิงภาพก่อนเช่าเหมือนเดิม)
        for mi in (x for x in manual if x["angle"] == angle):
            x, y, w, h = mi["bbox"]
            wmm, hmm = severity.measure(w, h, W)
            d = m.DamageDetection(image_id=aligned_rec.image_id, damage_type=mi["damage_type"], bbox_x=x, bbox_y=y,
                                  bbox_width=w, bbox_height=h, confidence=1.0, width_mm=wmm, height_mm=hmm, source="staff")
            db.add(d)
            db.flush()
            db.add(m.DamageComparison(rental_id=rental.rental_id, post_detection_id=d.detection_id, is_new_damage=mi["is_new"],
                                      damage_type=mi["damage_type"], severity=mi["severity"], description=mi["description"],
                                      angle=angle))
            summary["new_count" if mi["is_new"] else "existing_count"] += 1

    db.flush()
    assess(db, rental)
    rental.status = "post_inspected"
    db.commit()
    return summary


# ---------- ขั้นที่ 3: ประเมินค่าเสียหาย + ความคุ้มครอง ----------
def _reference(db: Session, damage_type: str, sev: str) -> m.DamageReference | None:
    ref = db.scalar(select(m.DamageReference).where(m.DamageReference.damage_type == damage_type,
                                                    m.DamageReference.severity == sev))
    return ref or db.scalar(select(m.DamageReference).where(m.DamageReference.damage_type == damage_type))


def assess(db: Session, rental: m.Rental, keep_adjustments: bool = True) -> pricing.Liability:
    all_comps = db.scalars(select(m.DamageComparison).where(m.DamageComparison.rental_id == rental.rental_id)).all()
    for c in all_comps:  # รายการที่ถูกเปลี่ยนเป็น "มีอยู่เดิม" -> ไม่คิดค่าเสียหาย
        if not c.is_new_damage and c.assessment is not None:
            db.delete(c.assessment)
            c.assessment = None
    db.flush()
    comps = [c for c in all_comps if c.is_new_damage]
    active = []
    for c in comps:
        a = c.assessment
        if a is None:
            ref = _reference(db, c.damage_type, c.severity)
            d = c.post_detection
            size = severity.key_size(c.damage_type, d.width_mm or 0, d.height_mm or 0) if d else 0
            est = pricing.item_cost(ref.price_min, ref.price_max, c.damage_type, c.severity, size) if ref else 0.0
            a = m.DamageAssessment(comparison_id=c.comparison_id, reference_id=ref.reference_id if ref else None,
                                   estimated_cost=est)
            db.add(a)
            c.assessment = a
        a.coverage_id = rental.coverage_id
        if a.status != "rejected":
            active.append(a)
    db.flush()
    costs = [float(a.adjusted_cost if a.adjusted_cost is not None else a.estimated_cost) for a in active]
    cov = rental.coverage
    lia = pricing.liability(costs, cov.type if cov else None, float(cov.excess) if cov else None, cov.name if cov else "")
    for a, part in zip(active, pricing.allocate(costs, lia.customer_pays)):
        a.customer_responsibility = part
    for c in comps:
        if c.assessment and c.assessment.status == "rejected":
            c.assessment.customer_responsibility = 0
    db.flush()
    return lia


def severity_label(s: str) -> str:
    return SEVERITIES.get(s, s)
