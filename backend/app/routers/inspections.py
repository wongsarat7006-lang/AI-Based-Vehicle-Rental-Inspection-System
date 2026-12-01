"""งานของพนักงานตรวจสภาพ: ถ่ายภาพ 8 จุด, ตรวจจับ, เปรียบเทียบ, ปรับแก้ และยืนยันผล"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models as m
from ..ai import severity
from ..config import ANGLE_CODES, DAMAGE_TYPES, STANDARD_ANGLES
from ..db import get_db
from ..security import require_staff
from ..services import pipeline, report as report_svc, serialize as ser, storage

router = APIRouter(prefix="/api", tags=["inspection"])


def _rental(db: Session, rid: int) -> m.Rental:
    r = db.get(m.Rental, rid)
    if not r:
        raise HTTPException(404, "ไม่พบรายการเช่า")
    return r


@router.get("/meta")
def meta():
    return {"angles": STANDARD_ANGLES, "damage_types": DAMAGE_TYPES, "detector": pipeline.detector_mode()}


@router.get("/staff/jobs")
def jobs(db: Session = Depends(get_db), _=Depends(require_staff)):
    today0 = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    rows = db.scalars(select(m.Rental).where(m.Rental.status != "closed").order_by(m.Rental.start_date)).all()
    items = []
    for r in rows:
        d = ser.rental_brief(r)
        if r.status in ("booked",):
            d["next_action"], d["action_label"] = "pre", "เริ่มตรวจสภาพก่อนเช่า"
        elif r.status == "pre_inspected":
            d["next_action"], d["action_label"] = "await_pickup_sign", "รอลูกค้าเลือกประกัน/เซ็นรับรถ"
        elif r.status == "picked_up":
            d["next_action"], d["action_label"] = "post", "เริ่มตรวจสภาพคืนรถ"
        else:
            d["next_action"], d["action_label"] = "review", "ตรวจสอบและยืนยันผล"
        items.append(d)
    done_today = db.scalar(select(func.count()).select_from(m.InspectionReport).where(
        m.InspectionReport.created_at >= today0)) or 0
    return {"stats": {"pending_pickup": sum(1 for i in items if i["next_action"] == "pre"),
                      "awaiting_return": sum(1 for i in items if i["next_action"] == "post"),
                      "done_today": done_today}, "items": items}


@router.get("/rentals/{rid}")
def rental_detail(rid: int, db: Session = Depends(get_db), _=Depends(require_staff)):
    return ser.rental_detail(db, _rental(db, rid))


@router.post("/rentals/{rid}/images")
async def upload_image(rid: int, phase: str = Form(...), angle: str = Form(...), file: UploadFile = File(...),
                       db: Session = Depends(get_db), user: m.User = Depends(require_staff)):
    r = _rental(db, rid)
    if phase not in ("pre", "post"):
        raise HTTPException(400, "phase ต้องเป็น pre หรือ post")
    if angle not in ANGLE_CODES and angle != "dashboard":
        raise HTTPException(400, "มุมถ่ายภาพไม่ถูกต้อง")
    if phase == "pre" and r.status not in ("booked", "pre_inspected"):
        raise HTTPException(409, "ส่งมอบรถแล้ว ไม่สามารถแก้ภาพก่อนเช่าได้")
    if phase == "post" and r.status not in ("picked_up", "post_inspected"):
        raise HTTPException(409, "ยังไม่ถึงขั้นตอนคืนรถ")
    data = await file.read()
    if len(data) > 15 * 1024 * 1024:
        raise HTTPException(413, "ไฟล์ใหญ่เกิน 15MB")
    try:
        rec = pipeline.ingest_image(db, r, phase, angle, data, user.staff.staff_id if user.staff else None)
    except ValueError as e:
        raise HTTPException(400, str(e))
    db.commit()
    db.refresh(rec)
    return ser.image(rec)


class DetectionPatch(BaseModel):
    is_rejected: bool


@router.patch("/detections/{did}")
def patch_detection(did: int, body: DetectionPatch, db: Session = Depends(get_db), _=Depends(require_staff)):
    d = db.get(m.DamageDetection, did) or _nf()
    d.is_rejected = body.is_rejected
    db.commit()
    return ser.detection(d)


class DetectionIn(BaseModel):
    damage_type: str
    bbox: list[float] = Field(min_length=4, max_length=4)


def _clamp_bbox(bbox: list[float], img: m.InspectionImage) -> tuple[float, float, float, float]:
    W, H = img.width or 1, img.height or 1
    x, y, w, h = bbox
    x, y = max(0.0, min(x, W - 1)), max(0.0, min(y, H - 1))
    w, h = min(w, W - x), min(h, H - y)
    if w < 4 or h < 4:
        raise HTTPException(400, "กรอบเล็กเกินไป")
    return x, y, w, h


def _staff_detection(db: Session, img: m.InspectionImage, damage_type: str, bbox: list[float]) -> m.DamageDetection:
    if damage_type not in DAMAGE_TYPES:
        raise HTTPException(400, "ประเภทไม่ถูกต้อง")
    x, y, w, h = _clamp_bbox(bbox, img)
    wmm, hmm = severity.measure(w, h, img.width or 1)
    d = m.DamageDetection(image_id=img.image_id, damage_type=damage_type, bbox_x=x, bbox_y=y, bbox_width=w, bbox_height=h,
                          confidence=1.0, width_mm=wmm, height_mm=hmm, source="staff")
    db.add(d)
    db.flush()
    return d


@router.post("/images/{iid}/detections")
def add_detection(iid: int, body: DetectionIn, db: Session = Depends(get_db), _=Depends(require_staff)):
    """พนักงานเพิ่มร่องรอยเดิมที่ AI ตรวจไม่พบ (บนภาพก่อนเช่า)"""
    img = db.get(m.InspectionImage, iid) or _nf()
    if img.inspection_type != "pre" or img.image_type != "original":
        raise HTTPException(400, "เพิ่มร่องรอยเดิมได้เฉพาะภาพก่อนเช่า — ความเสียหายตอนคืนรถให้เพิ่มที่หน้าตรวจสอบผล")
    if img.rental.status not in ("booked", "pre_inspected"):
        raise HTTPException(409, "ส่งมอบรถแล้ว ไม่สามารถแก้ไขภาพก่อนเช่าได้")
    d = _staff_detection(db, img, body.damage_type, body.bbox)
    db.commit()
    return ser.detection(d)


@router.delete("/detections/{did}")
def delete_detection(did: int, db: Session = Depends(get_db), _=Depends(require_staff)):
    """ลบรอยที่พนักงานเพิ่มเอง (รอยจาก AI ให้ใช้การปฏิเสธแทน เพื่อเก็บสถิติ correction rate)"""
    d = db.get(m.DamageDetection, did) or _nf()
    if d.source != "staff":
        raise HTTPException(400, "รอยที่ AI ตรวจพบให้ใช้ 'ไม่ใช่รอย' แทนการลบ")
    if d.image.rental.status not in ("booked", "pre_inspected"):
        raise HTTPException(409, "ส่งมอบรถแล้ว ไม่สามารถแก้ไขได้")
    db.delete(d)
    db.commit()
    return {"ok": True}


class ManualDamageIn(BaseModel):
    angle: str
    damage_type: str
    bbox: list[float] = Field(min_length=4, max_length=4)  # พิกัดบนภาพหลังคืนรถที่จัดตำแหน่งแล้ว
    severity: str | None = Field(default=None, pattern="^(minor|moderate|severe)$")


@router.post("/rentals/{rid}/comparisons")
def add_manual_damage(rid: int, body: ManualDamageIn, db: Session = Depends(get_db), _=Depends(require_staff)):
    """พนักงานเพิ่มความเสียหายใหม่ที่ AI ตรวจไม่พบตอนคืนรถ -> คิดราคาและรวมในยอดผู้เช่าอัตโนมัติ"""
    r = _rental(db, rid)
    if r.status != "post_inspected":
        raise HTTPException(409, "ต้องประมวลผลภาพคืนรถก่อน")
    img = next((i for i in r.images if i.inspection_type == "post" and i.image_type == "aligned" and i.angle == body.angle), None)
    if img is None:
        raise HTTPException(404, "ไม่พบภาพหลังคืนรถของมุมนี้")
    d = _staff_detection(db, img, body.damage_type, body.bbox)
    sev, _ = severity.classify(d.damage_type, d.width_mm or 0, d.height_mm or 0)
    desc = f"{DAMAGE_TYPES[d.damage_type]} {severity.describe(d.damage_type, d.width_mm or 0, d.height_mm or 0)} (พนักงานเพิ่ม)"
    db.add(m.DamageComparison(rental_id=rid, post_detection_id=d.detection_id, is_new_damage=True,
                              damage_type=d.damage_type, severity=body.severity or sev, description=desc, angle=body.angle))
    db.flush()
    pipeline.assess(db, r)
    db.commit()
    db.refresh(r)
    return ser.rental_detail(db, r)


@router.delete("/comparisons/{cid}")
def delete_manual_damage(cid: int, db: Session = Depends(get_db), _=Depends(require_staff)):
    """ลบรายการที่พนักงานเพิ่มเอง (รายการจาก AI ให้ใช้ 'มีอยู่เดิม' หรือ 'ไม่คิดเงิน')"""
    c = db.get(m.DamageComparison, cid) or _nf()
    if c.post_detection is None or c.post_detection.source != "staff":
        raise HTTPException(400, "รายการจาก AI ลบไม่ได้ ให้เปลี่ยนเป็น 'มีอยู่เดิม' หรือ 'ไม่คิดเงิน'")
    r = _rental(db, c.rental_id)
    if r.status != "post_inspected":
        raise HTTPException(409, "ปิดงานแล้ว ไม่สามารถแก้ไขได้")
    det = c.post_detection
    db.delete(c)
    db.delete(det)
    db.flush()
    pipeline.assess(db, r)
    db.commit()
    db.refresh(r)
    return ser.rental_detail(db, r)


def _nf():
    raise HTTPException(404, "ไม่พบข้อมูล")


class PhaseInfo(BaseModel):
    mileage: int | None = None
    fuel: int | None = Field(default=None, ge=0, le=100)
    notes: str = ""
    draft: bool = False


def _upsert_report(db: Session, r: m.Rental, kind: str) -> m.InspectionReport:
    rp = next((x for x in r.reports if x.report_type == kind), None)
    if rp is None:
        rp = m.InspectionReport(rental_id=r.rental_id, report_type=kind)
        db.add(rp)
        r.reports.append(rp)
    return rp


@router.post("/rentals/{rid}/pre/complete")
def complete_pre(rid: int, body: PhaseInfo, db: Session = Depends(get_db), user: m.User = Depends(require_staff)):
    r = _rental(db, rid)
    r.pickup_mileage, r.pickup_fuel, r.pickup_notes = body.mileage, body.fuel, body.notes
    if body.draft:
        db.commit()
        return {"ok": True, "draft": True}
    have = {i.angle for i in r.images if i.inspection_type == "pre" and i.image_type == "original"}
    missing = [a for a in ANGLE_CODES if a not in have]
    if missing:
        raise HTTPException(400, f"ยังถ่ายภาพไม่ครบ: {', '.join(missing)}")
    if body.mileage is None:
        raise HTTPException(400, "กรุณาบันทึกเลขไมล์")
    rp = _upsert_report(db, r, "pickup")
    n = sum(1 for i in r.images if i.inspection_type == "pre" for d in i.detections if not d.is_rejected)
    rp.summary = f"ตรวจสภาพก่อนเช่าครบ 8 จุด พบร่องรอยเดิม {n} จุด"
    rp.status = "pending_signature" if rp.signature is None else rp.status
    rp.confirmed_by_staff_id = user.staff.staff_id if user.staff else None
    rp.confirmed_at = datetime.now()
    r.status = "pre_inspected"
    db.commit()
    return ser.rental_detail(db, r)


@router.post("/rentals/{rid}/post/process")
def process_post(rid: int, body: PhaseInfo, db: Session = Depends(get_db), _=Depends(require_staff)):
    r = _rental(db, rid)
    if r.status not in ("picked_up", "post_inspected"):
        raise HTTPException(409, "สัญญานี้ยังไม่อยู่ในขั้นตอนคืนรถ")
    r.return_mileage, r.return_fuel, r.return_notes = body.mileage, body.fuel, body.notes
    have = {i.angle for i in r.images if i.inspection_type == "post" and i.image_type == "original"}
    missing = [a for a in ANGLE_CODES if a not in have]
    if missing and not body.draft:
        raise HTTPException(400, f"ยังถ่ายภาพไม่ครบ: {', '.join(missing)}")
    summary = pipeline.run_comparison(db, r)
    db.refresh(r)
    return {"summary": summary, "rental": ser.rental_detail(db, r)}


class ComparisonPatch(BaseModel):
    is_new_damage: bool | None = None
    severity: str | None = Field(default=None, pattern="^(minor|moderate|severe)$")
    damage_type: str | None = None


@router.patch("/comparisons/{cid}")
def patch_comparison(cid: int, body: ComparisonPatch, db: Session = Depends(get_db), _=Depends(require_staff)):
    c = db.get(m.DamageComparison, cid) or _nf()
    changed_price = False
    if body.is_new_damage is not None:
        c.is_new_damage = body.is_new_damage
    if body.severity and body.severity != c.severity:
        c.severity, changed_price = body.severity, True
    if body.damage_type and body.damage_type in DAMAGE_TYPES and body.damage_type != c.damage_type:
        c.damage_type, changed_price = body.damage_type, True
    if changed_price and c.assessment:
        db.delete(c.assessment)
        c.assessment = None
    db.flush()
    r = db.get(m.Rental, c.rental_id)
    pipeline.assess(db, r)
    db.commit()
    return ser.rental_detail(db, r)


class AssessmentPatch(BaseModel):
    adjusted_cost: float | None = Field(default=None, ge=0)
    status: str | None = Field(default=None, pattern="^(pending|confirmed|rejected)$")


@router.patch("/assessments/{aid}")
def patch_assessment(aid: int, body: AssessmentPatch, db: Session = Depends(get_db), _=Depends(require_staff)):
    a = db.get(m.DamageAssessment, aid) or _nf()
    if "adjusted_cost" in body.model_fields_set:
        a.adjusted_cost = body.adjusted_cost
    if body.status:
        a.status = body.status
    r = db.get(m.Rental, a.comparison.rental_id)
    pipeline.assess(db, r)
    db.commit()
    return ser.rental_detail(db, r)


class CoverageSet(BaseModel):
    coverage_id: int | None


@router.post("/rentals/{rid}/coverage")
def set_coverage(rid: int, body: CoverageSet, db: Session = Depends(get_db), _=Depends(require_staff)):
    r = _rental(db, rid)
    r.coverage_id = body.coverage_id
    r.insurance_decided_at = datetime.now()
    db.flush()
    db.refresh(r)
    pipeline.assess(db, r)
    db.commit()
    return ser.rental_detail(db, r)


@router.post("/rentals/{rid}/post/confirm")
def confirm_post(rid: int, db: Session = Depends(get_db), user: m.User = Depends(require_staff)):
    """พนักงานยืนยันผล -> สร้างรายงานคืนรถให้ลูกค้าตรวจสอบและลงนาม"""
    r = _rental(db, rid)
    if r.status != "post_inspected":
        raise HTTPException(409, "ต้องประมวลผลภาพคืนรถก่อน")
    lia = pipeline.assess(db, r)
    for c in db.scalars(select(m.DamageComparison).where(m.DamageComparison.rental_id == rid)).all():
        if c.assessment and c.assessment.status == "pending":
            c.assessment.status = "confirmed"
    rp = _upsert_report(db, r, "return")
    n_new = sum(1 for c in db.scalars(select(m.DamageComparison).where(
        m.DamageComparison.rental_id == rid, m.DamageComparison.is_new_damage.is_(True))).all()
        if not (c.assessment and c.assessment.status == "rejected"))
    rp.summary = (f"พบความเสียหายใหม่ {n_new} จุด ค่าเสียหายรวม {lia.total_damage:,.0f} บาท" if n_new
                  else "ไม่พบความเสียหายใหม่")
    rp.total_damage, rp.customer_liability = lia.total_damage, lia.customer_pays
    rp.status = "pending_signature"
    rp.confirmed_by_staff_id = user.staff.staff_id if user.staff else None
    rp.confirmed_at = datetime.now()
    if rp.signature is not None:  # แก้ผลหลังลูกค้าเซ็นแล้ว -> ต้องเซ็นใหม่
        db.delete(rp.signature)
    db.commit()
    db.refresh(r)
    return ser.rental_detail(db, r)


@router.get("/rentals/{rid}/reports/{kind}.pdf")
def report_pdf(rid: int, kind: str, db: Session = Depends(get_db), _=Depends(require_staff)):
    r = _rental(db, rid)
    return pdf_response(db, r, kind)


def pdf_response(db: Session, r: m.Rental, kind: str) -> Response:
    rp = next((x for x in r.reports if x.report_type == kind), None)
    if rp is None:
        raise HTTPException(404, "ยังไม่มีรายงาน")
    _, lia = ser.comparisons(db, r)
    pdf = report_svc.build_pdf(r, rp, lia if kind == "return" else None)
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="report-{r.rental_id}-{kind}.pdf"'})


def archive_pdf(db: Session, r: m.Rental, rp: m.InspectionReport):
    _, lia = ser.comparisons(db, r)
    pdf = report_svc.build_pdf(r, rp, lia if rp.report_type == "return" else None)
    rp.file_url = storage.save_bytes(pdf, f"rentals/{r.rental_id}/reports", ".pdf", "application/pdf")
