"""Web Dashboard ของผู้ดูแลระบบ: จัดการรถ/ลูกค้า/การเช่า/ราคาอ้างอิง/ความคุ้มครอง/ผู้ใช้ และสถิติ"""
from __future__ import annotations

import secrets
from collections import defaultdict
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models as m
from ..config import DAMAGE_TYPES, STANDARD_ANGLES, settings
from ..db import get_db
from ..security import hash_password, require_admin, require_staff
from ..services import availability, serialize as ser
from ..services.pipeline import detector_mode

router = APIRouter(prefix="/api", tags=["admin"])
ANGLE_LABEL = {a["code"]: a["label"] for a in STANDARD_ANGLES}


def _commit(db: Session):
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(409, f"ข้อมูลซ้ำหรือขัดแย้งกับข้อมูลอื่น: {e.orig}")


# ---------------- Vehicles ----------------
class VehicleIn(BaseModel):
    license_plate: str
    brand: str
    model: str
    year: int = Field(ge=1980, le=2100)
    color: str = ""
    status: str = "available"
    daily_price: float = Field(default=0, ge=0)


@router.get("/vehicles")
def list_vehicles(db: Session = Depends(get_db), _=Depends(require_staff)):
    vs = db.scalars(select(m.Vehicle).order_by(m.Vehicle.vehicle_id)).all()
    out = []
    for v in vs:
        d = ser.vehicle(v)
        last = db.scalar(select(m.Rental).where(m.Rental.vehicle_id == v.vehicle_id).order_by(m.Rental.rental_id.desc()))
        angles = set()
        if last:
            angles = {i.angle for i in last.images if i.inspection_type == "pre" and i.image_type == "original"}
        d["reference_images"] = len(angles)
        d["rental_count"] = db.scalar(select(func.count()).select_from(m.Rental).where(m.Rental.vehicle_id == v.vehicle_id))
        out.append(d)
    return out


@router.post("/vehicles")
def create_vehicle(body: VehicleIn, db: Session = Depends(get_db), _=Depends(require_admin)):
    v = m.Vehicle(**body.model_dump())
    db.add(v)
    _commit(db)
    return ser.vehicle(v)


@router.put("/vehicles/{vid}")
def update_vehicle(vid: int, body: VehicleIn, db: Session = Depends(get_db), _=Depends(require_admin)):
    v = db.get(m.Vehicle, vid) or _404()
    for k, val in body.model_dump().items():
        setattr(v, k, val)
    _commit(db)
    return ser.vehicle(v)


@router.delete("/vehicles/{vid}")
def delete_vehicle(vid: int, db: Session = Depends(get_db), _=Depends(require_admin)):
    v = db.get(m.Vehicle, vid) or _404()
    n = db.scalar(select(func.count()).select_from(m.Rental).where(m.Rental.vehicle_id == vid)) or 0
    if n:
        raise HTTPException(409, f"รถคันนี้มีประวัติการเช่า {n} สัญญา ลบไม่ได้ — เปลี่ยนสถานะเป็น 'ซ่อมบำรุง' แทน")
    db.delete(v)
    _commit(db)
    return {"ok": True}


def _404():
    raise HTTPException(404, "ไม่พบข้อมูล")


# ---------------- Customers ----------------
class CustomerIn(BaseModel):
    name: str
    phone: str
    email: str = ""
    id_card: str = ""
    driver_license: str = ""


@router.get("/customers")
def list_customers(db: Session = Depends(get_db), _=Depends(require_staff)):
    return [ser.customer(c) for c in db.scalars(select(m.Customer).order_by(m.Customer.customer_id.desc())).all()]


@router.post("/customers")
def create_customer(body: CustomerIn, db: Session = Depends(get_db), _=Depends(require_staff)):
    c = m.Customer(**body.model_dump())
    db.add(c)
    _commit(db)
    return ser.customer(c)


# ---------------- Rentals ----------------
class RentalIn(BaseModel):
    vehicle_id: int
    customer_id: int | None = None
    customer: CustomerIn | None = None
    coverage_id: int | None = None
    start_date: datetime
    end_date: datetime
    total_price: float = 0


@router.get("/rentals")
def list_rentals(status: str | None = None, q: str | None = None, db: Session = Depends(get_db), _=Depends(require_staff)):
    stmt = select(m.Rental).order_by(m.Rental.start_date.desc())
    if status:
        stmt = stmt.where(m.Rental.status.in_(status.split(",")))
    rows = db.scalars(stmt).all()
    out = [ser.rental_brief(r) for r in rows]
    if q:
        ql = q.lower()
        out = [r for r in out if ql in r["vehicle"]["license_plate"].lower() or ql in r["customer"]["name"].lower()
               or ql in r["customer"]["phone"] or ql == str(r["rental_id"])]
    return out


@router.post("/rentals")
def create_rental(body: RentalIn, db: Session = Depends(get_db), _=Depends(require_staff)):
    if body.end_date <= body.start_date:
        raise HTTPException(400, "วันคืนรถต้องหลังวันรับรถ")
    v = db.get(m.Vehicle, body.vehicle_id) or _404()
    if v.status == "maintenance":
        raise HTTPException(409, "รถคันนี้อยู่ระหว่างซ่อมบำรุง")
    conflict = availability.conflicting_rental(db, v.vehicle_id, body.start_date, body.end_date)
    if conflict:
        raise HTTPException(409, f"รถคันนี้มีสัญญาเช่า #{conflict.rental_id} ชนช่วงเวลานี้อยู่แล้ว")
    cid = body.customer_id
    if cid is None:
        if body.customer is None:
            raise HTTPException(400, "ต้องระบุลูกค้า")
        c = m.Customer(**body.customer.model_dump())
        db.add(c)
        db.flush()
        cid = c.customer_id
    r = m.Rental(vehicle_id=body.vehicle_id, customer_id=cid, coverage_id=body.coverage_id,
                 start_date=body.start_date, end_date=body.end_date, total_price=body.total_price,
                 access_token=secrets.token_urlsafe(24))
    db.add(r)
    _commit(db)
    return ser.rental_brief(r)


@router.delete("/rentals/{rid}")
def delete_rental(rid: int, db: Session = Depends(get_db), _=Depends(require_admin)):
    """ลบสัญญาที่สร้างผิด — ได้เฉพาะสัญญาที่ยังไม่ส่งมอบรถ เพื่อไม่ให้หลักฐานการตรวจสภาพหายไป"""
    r = db.get(m.Rental, rid) or _404()
    if r.status not in ("booked", "pre_inspected"):
        raise HTTPException(409, "ส่งมอบรถแล้ว ลบสัญญาไม่ได้ (ต้องเก็บเป็นหลักฐาน)")
    for c in db.scalars(select(m.DamageComparison).where(m.DamageComparison.rental_id == rid)).all():
        db.delete(c)
    db.delete(r)
    _commit(db)
    return {"ok": True}


# ---------------- Coverage ----------------
class CoverageIn(BaseModel):
    name: str
    type: str = Field(pattern="^(none|cdw|scdw)$")
    excess: float = 0
    daily_price: float = 0
    description: str = ""
    is_active: bool = True


@router.get("/coverage")
def list_coverage(db: Session = Depends(get_db)):
    return [ser.coverage(c) for c in db.scalars(select(m.Coverage).order_by(m.Coverage.coverage_id)).all()]


@router.post("/coverage")
def create_coverage(body: CoverageIn, db: Session = Depends(get_db), _=Depends(require_admin)):
    c = m.Coverage(**body.model_dump())
    db.add(c)
    _commit(db)
    return ser.coverage(c)


@router.put("/coverage/{cid}")
def update_coverage(cid: int, body: CoverageIn, db: Session = Depends(get_db), _=Depends(require_admin)):
    c = db.get(m.Coverage, cid) or _404()
    for k, v in body.model_dump().items():
        setattr(c, k, v)
    _commit(db)
    return ser.coverage(c)


# ---------------- Damage references ----------------
class RefIn(BaseModel):
    damage_type: str
    severity: str = Field(pattern="^(minor|moderate|severe)$")
    description: str = ""
    price_min: float = Field(ge=0)
    price_max: float = Field(ge=0)


@router.get("/references")
def list_refs(db: Session = Depends(get_db), _=Depends(require_staff)):
    return [ser.reference(r) for r in db.scalars(select(m.DamageReference).order_by(m.DamageReference.reference_id)).all()]


@router.post("/references")
def create_ref(body: RefIn, db: Session = Depends(get_db), _=Depends(require_admin)):
    if body.damage_type not in DAMAGE_TYPES:
        raise HTTPException(400, "ประเภทความเสียหายไม่ถูกต้อง")
    if body.price_max < body.price_min:
        raise HTTPException(400, "ราคาสูงสุดต้องไม่น้อยกว่าราคาต่ำสุด")
    r = m.DamageReference(**body.model_dump())
    db.add(r)
    _commit(db)
    return ser.reference(r)


@router.put("/references/{rid}")
def update_ref(rid: int, body: RefIn, db: Session = Depends(get_db), _=Depends(require_admin)):
    if body.price_max < body.price_min:
        raise HTTPException(400, "ราคาสูงสุดต้องไม่น้อยกว่าราคาต่ำสุด")
    r = db.get(m.DamageReference, rid) or _404()
    for k, v in body.model_dump().items():
        setattr(r, k, v)
    _commit(db)
    return ser.reference(r)


# ---------------- Users ----------------
class UserIn(BaseModel):
    name: str
    email: str
    password: str = Field(min_length=6)
    role: str = Field(pattern="^(admin|staff)$")
    employee_id: str | None = None
    position: str = "พนักงานตรวจสภาพรถ"


@router.get("/users")
def list_users(db: Session = Depends(get_db), _=Depends(require_admin)):
    return [{"user_id": u.user_id, "name": u.name, "email": u.email, "role": u.role, "is_active": u.is_active,
             "employee_id": u.staff.employee_id if u.staff else None, "created_at": u.created_at}
            for u in db.scalars(select(m.User).order_by(m.User.user_id)).all()]


@router.post("/users")
def create_user(body: UserIn, db: Session = Depends(get_db), _=Depends(require_admin)):
    email = body.email.strip().lower()
    if db.scalar(select(m.User).where(m.User.email == email)):
        raise HTTPException(409, "อีเมลนี้มีผู้ใช้แล้ว")
    if body.employee_id and db.scalar(select(m.Staff).where(m.Staff.employee_id == body.employee_id)):
        raise HTTPException(409, "รหัสพนักงานนี้มีอยู่แล้ว")
    u = m.User(name=body.name, email=email, password_hash=hash_password(body.password), role=body.role)
    db.add(u)
    db.flush()
    if body.role == "staff":
        db.add(m.Staff(user_id=u.user_id, employee_id=body.employee_id or f"EMP{u.user_id:04d}", position=body.position))
    else:
        db.add(m.Admin(user_id=u.user_id))
    _commit(db)
    return {"user_id": u.user_id}


class UserPatch(BaseModel):
    name: str | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=6)


@router.patch("/users/{uid}")
def update_user(uid: int, body: UserPatch, db: Session = Depends(get_db), me: m.User = Depends(require_admin)):
    """แก้ชื่อ, ปิด/เปิดบัญชี, ตั้งรหัสผ่านใหม่ (ไม่ลบบัญชี เพื่อเก็บประวัติว่าใครตรวจรถคันไหน)"""
    u = db.get(m.User, uid) or _404()
    if body.is_active is False and u.user_id == me.user_id:
        raise HTTPException(400, "ปิดบัญชีของตัวเองไม่ได้")
    if body.name:
        u.name = body.name
    if body.is_active is not None:
        u.is_active = body.is_active
    if body.password:
        u.password_hash = hash_password(body.password)
    _commit(db)
    return {"user_id": u.user_id, "name": u.name, "is_active": u.is_active}


# ---------------- Dashboard statistics ----------------
@router.get("/admin/stats")
def stats(db: Session = Depends(get_db), _=Depends(require_admin)):
    now = datetime.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    prev_start = (month_start - timedelta(days=1)).replace(day=1)

    def _count_insp(phase, a, b):
        return db.scalar(select(func.count(func.distinct(m.InspectionImage.rental_id))).where(
            m.InspectionImage.inspection_type == phase, m.InspectionImage.image_type == "original",
            m.InspectionImage.taken_at >= a, m.InspectionImage.taken_at < b)) or 0

    pre_m, post_m = _count_insp("pre", month_start, now + timedelta(days=1)), _count_insp("post", month_start, now + timedelta(days=1))
    pre_p, post_p = _count_insp("pre", prev_start, month_start), _count_insp("post", prev_start, month_start)

    comps = db.scalars(select(m.DamageComparison).where(m.DamageComparison.is_new_damage.is_(True))).all()
    by_type = defaultdict(lambda: {"count": 0, "cost": 0.0})
    total_cost = cust = 0.0
    for c in comps:
        a = c.assessment
        if a and a.status == "rejected":
            continue
        cost = ser.num(a.adjusted_cost if a and a.adjusted_cost is not None else (a.estimated_cost if a else 0))
        by_type[c.damage_type]["count"] += 1
        by_type[c.damage_type]["cost"] += cost
        total_cost += cost
        cust += ser.num(a.customer_responsibility) if a else 0
    damage_stats = [{"damage_type": k, "label": v, "count": by_type[k]["count"],
                     "avg_cost": round(by_type[k]["cost"] / by_type[k]["count"], 0) if by_type[k]["count"] else 0}
                    for k, v in DAMAGE_TYPES.items()]

    ai = db.scalars(select(m.DamageDetection).where(m.DamageDetection.source == "ai")).all()
    rejected = sum(1 for d in ai if d.is_rejected)
    manual = db.scalar(select(func.count()).select_from(m.DamageDetection).where(m.DamageDetection.source == "staff")) or 0

    # การแจ้งเตือนด่วน
    alerts = []
    for rp in db.scalars(select(m.InspectionReport).where(m.InspectionReport.status == "pending_signature")).all():
        hours = (now - rp.created_at).total_seconds() / 3600
        if hours > 2:
            alerts.append({"level": "high" if hours > 24 else "medium", "type": "unsigned",
                           "message": f"ลูกค้า {rp.rental.customer.name} ยังไม่ยืนยันรายงาน{'คืนรถ' if rp.report_type == 'return' else 'รับรถ'} "
                                      f"(ค้าง {hours:.0f} ชม.)", "rental_id": rp.rental_id, "phone": rp.rental.customer.phone})
    for r in db.scalars(select(m.Rental).where(m.Rental.status.in_(["picked_up"]), m.Rental.end_date < now)).all():
        alerts.append({"level": "high", "type": "overdue", "message": f"รถ {r.vehicle.license_plate} เลยกำหนดคืน",
                       "rental_id": r.rental_id, "phone": r.customer.phone})
    low_q = db.scalars(select(m.InspectionImage).where(m.InspectionImage.image_type == "original",
                                                     m.InspectionImage.quality_score < 0.35)).all()
    for i in low_q[:5]:
        alerts.append({"level": "low", "type": "quality", "message": f"ภาพ{ANGLE_LABEL.get(i.angle, i.angle)} ของสัญญา #{i.rental_id} คุณภาพต่ำ ({i.quality_note or 'ควรถ่ายซ้ำ'})",
                       "rental_id": i.rental_id})

    recent = []
    for rp in db.scalars(select(m.InspectionReport).order_by(m.InspectionReport.created_at.desc()).limit(10)).all():
        r = rp.rental
        recent.append({"report_id": rp.report_id, "rental_id": r.rental_id, "report_type": rp.report_type,
                       "license_plate": r.vehicle.license_plate, "vehicle": f"{r.vehicle.brand} {r.vehicle.model}",
                       "customer": r.customer.name, "created_at": rp.created_at, "status": rp.status,
                       "customer_liability": ser.num(rp.customer_liability), "total_damage": ser.num(rp.total_damage)})

    pending = db.scalar(select(func.count()).select_from(m.Rental).where(m.Rental.status.in_(["booked", "pre_inspected", "post_inspected"]))) or 0
    return {
        "inspections": {"pre": pre_m, "post": post_m, "total": pre_m + post_m, "prev_total": pre_p + post_p},
        "new_damages": len([c for c in comps if not (c.assessment and c.assessment.status == "rejected")]),
        "cost": {"total": round(total_cost, 2), "customer": round(cust, 2), "covered": round(total_cost - cust, 2)},
        "pending": pending,
        "damage_by_type": damage_stats,
        "model": {"mode": detector_mode(), "path": str(settings.MODEL_PATH.name),
                  "avg_confidence": round(sum(d.confidence for d in ai) / len(ai), 3) if ai else None,
                  "ai_detections": len(ai), "rejected": rejected, "manual_added": manual,
                  "correction_rate": round((rejected + manual) / max(1, len(ai) + manual), 3)},
        "alerts": alerts, "recent": recent,
        "fleet": {s: db.scalar(select(func.count()).select_from(m.Vehicle).where(m.Vehicle.status == s)) or 0
                  for s in ("available", "rented", "maintenance")},
    }
