"""เช็กว่ารถว่างในช่วงวันที่ที่กำหนดหรือไม่ — ใช้กันการจองซ้อน (double booking)
ทั้งฝั่งแอดมิน/พนักงานสร้างสัญญาเอง และฝั่งลูกค้าจองออนไลน์
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m

# สถานะสัญญาที่ยังจับรถคันนั้นอยู่ (ปิดงานแล้วไม่กันช่วงเวลาอื่นอีก)
ACTIVE_STATUSES = ("booked", "pre_inspected", "picked_up", "post_inspected")


def conflicting_rental(db: Session, vehicle_id: int, start: datetime, end: datetime,
                        exclude_rental_id: int | None = None) -> m.Rental | None:
    """คืนสัญญาที่ช่วงเวลาทับกับ [start, end) ของรถคันนี้ (ถ้ามี)"""
    stmt = select(m.Rental).where(m.Rental.vehicle_id == vehicle_id, m.Rental.status.in_(ACTIVE_STATUSES),
                                   m.Rental.start_date < end, m.Rental.end_date > start)
    if exclude_rental_id is not None:
        stmt = stmt.where(m.Rental.rental_id != exclude_rental_id)
    return db.scalar(stmt)


def available_vehicles(db: Session, start: datetime, end: datetime) -> list[m.Vehicle]:
    """รถที่ไม่อยู่ระหว่างซ่อมบำรุงและไม่มีสัญญาอื่นชนช่วงเวลานี้"""
    vs = db.scalars(select(m.Vehicle).where(m.Vehicle.status != "maintenance").order_by(m.Vehicle.vehicle_id)).all()
    return [v for v in vs if conflicting_rental(db, v.vehicle_id, start, end) is None]
