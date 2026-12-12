"""หน้าลูกค้า (เข้าผ่านลิงก์ ไม่ต้องมีบัญชี): จองรถ, ดูภาพ, เลือกซื้อความคุ้มครอง, เซ็นรับรถ/คืนรถ"""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta
from math import ceil

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models as m
from ..db import get_db
from ..services import availability, pipeline, serialize as ser
from .inspections import archive_pdf, pdf_response

router = APIRouter(prefix="/api/public", tags=["customer"])


def _by_token(db: Session, token: str) -> m.Rental:
    r = db.scalar(select(m.Rental).where(m.Rental.access_token == token))
    if not r:
        raise HTTPException(404, "ลิงก์ไม่ถูกต้องหรือหมดอายุ")
    return r


# ---------------- จองรถออนไลน์ (ไม่ต้องมีบัญชี) ----------------
class PublicCustomerIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    phone: str = Field(min_length=6, max_length=20)
    email: str = ""
    id_card: str = ""
    driver_license: str = ""


class BookingIn(BaseModel):
    vehicle_id: int
    start_date: datetime
    end_date: datetime
    customer: PublicCustomerIn


@router.get("/vehicles")
def available_vehicles(start_date: datetime, end_date: datetime, db: Session = Depends(get_db)):
    """รถที่ว่างในช่วงวันที่ที่ลูกค้าเลือก สำหรับหน้าจองออนไลน์"""
    if end_date <= start_date:
        raise HTTPException(400, "วันคืนรถต้องหลังวันรับรถ")
    return [ser.vehicle(v) for v in availability.available_vehicles(db, start_date, end_date)]


@router.post("/bookings")
def create_booking(body: BookingIn, db: Session = Depends(get_db)):
    """ลูกค้าจองรถเอง: สร้างลูกค้า + สัญญาเช่าสถานะ 'booked' แล้วคืนลิงก์ติดตามสถานะ"""
    if body.end_date <= body.start_date:
        raise HTTPException(400, "วันคืนรถต้องหลังวันรับรถ")
    if body.start_date < datetime.now() - timedelta(minutes=5):
        raise HTTPException(400, "เลือกวันรับรถล่วงหน้าเท่านั้น")
    v = db.get(m.Vehicle, body.vehicle_id)
    if not v:
        raise HTTPException(404, "ไม่พบรถคันนี้")
    if v.status == "maintenance":
        raise HTTPException(409, "รถคันนี้ไม่พร้อมให้เช่าในขณะนี้")
    if availability.conflicting_rental(db, v.vehicle_id, body.start_date, body.end_date):
        raise HTTPException(409, "รถคันนี้ถูกจองในช่วงเวลาที่เลือกแล้ว กรุณาเลือกวันอื่นหรือรถคันอื่น")
    c = m.Customer(**body.customer.model_dump())
    db.add(c)
    db.flush()
    days = max(1, ceil((body.end_date - body.start_date).total_seconds() / 86400))
    r = m.Rental(vehicle_id=v.vehicle_id, customer_id=c.customer_id, start_date=body.start_date, end_date=body.end_date,
                 total_price=round(float(v.daily_price) * days, 2), access_token=secrets.token_urlsafe(24))
    db.add(r)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(409, f"ไม่สามารถสร้างการจองได้: {e.orig}")
    return ser.rental_brief(r)


@router.get("/{token}")
def view(token: str, db: Session = Depends(get_db)):
    r = _by_token(db, token)
    d = ser.rental_detail(db, r, for_customer=True)
    d["coverage_options"] = [ser.coverage(c) for c in db.scalars(
        select(m.Coverage).where(m.Coverage.is_active.is_(True)).order_by(m.Coverage.coverage_id)).all()]
    days = max(1, round((r.end_date - r.start_date).total_seconds() / 86400))
    d["rental_days"] = days
    pickup = d["reports"].get("pickup")
    d["can_choose_coverage"] = r.status in ("booked", "pre_inspected") and not (pickup and pickup["signature"])
    return d


class CoverageChoice(BaseModel):
    coverage_id: int | None  # None = ไม่ซื้อ


@router.post("/{token}/coverage")
def choose_coverage(token: str, body: CoverageChoice, db: Session = Depends(get_db)):
    r = _by_token(db, token)
    pickup = next((x for x in r.reports if x.report_type == "pickup"), None)
    if r.status not in ("booked", "pre_inspected") or (pickup and pickup.signature):
        raise HTTPException(409, "ไม่สามารถเปลี่ยนความคุ้มครองหลังรับรถแล้ว")
    if body.coverage_id is not None:
        c = db.get(m.Coverage, body.coverage_id)
        if not c or not c.is_active:
            raise HTTPException(400, "ไม่พบแพ็กเกจความคุ้มครอง")
    r.coverage_id = body.coverage_id
    r.insurance_decided_at = datetime.now()
    db.commit()
    return view(token, db)


class SignIn(BaseModel):
    report_type: str = Field(pattern="^(pickup|return)$")
    signer_name: str = Field(min_length=1, max_length=100)
    signature_data: str = Field(min_length=50)
    accept: bool


@router.post("/{token}/sign")
def sign(token: str, body: SignIn, request: Request, db: Session = Depends(get_db)):
    r = _by_token(db, token)
    if not body.accept:
        raise HTTPException(400, "กรุณายืนยันว่าได้ตรวจสอบข้อมูลแล้ว")
    if not body.signature_data.startswith("data:image/png;base64,"):
        raise HTTPException(400, "รูปแบบลายเซ็นไม่ถูกต้อง")
    rp = next((x for x in r.reports if x.report_type == body.report_type), None)
    if rp is None or rp.status != "pending_signature":
        raise HTTPException(409, "รายงานยังไม่พร้อมให้ลงนาม หรือได้ลงนามไปแล้ว")
    if body.report_type == "pickup" and r.insurance_decided_at is None:
        raise HTTPException(400, "กรุณาเลือกว่าจะซื้อความคุ้มครองหรือไม่ก่อนเซ็นรับรถ")
    ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "").split(",")[0].strip()
    rp.signature = m.Signature(report_id=rp.report_id, customer_id=r.customer_id, signer_name=body.signer_name,
                               signature_data=body.signature_data, ip_address=ip,
                               user_agent=request.headers.get("user-agent", "")[:255])
    rp.status = "signed"
    if body.report_type == "pickup":
        r.status = "picked_up"
        r.vehicle.status = "rented"
    else:
        r.status = "closed"
        r.vehicle.status = "available"
    db.flush()
    archive_pdf(db, r, rp)
    db.commit()
    return view(token, db)


@router.get("/{token}/reports/{kind}.pdf")
def pdf(token: str, kind: str, db: Session = Depends(get_db)):
    return pdf_response(db, _by_token(db, token), kind)
