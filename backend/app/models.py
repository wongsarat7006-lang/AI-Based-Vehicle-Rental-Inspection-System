"""โมเดลฐานข้อมูล 14 ตาราง ตามพจนานุกรมข้อมูล (ตารางที่ 3.24–3.38)

คอลัมน์ที่เพิ่มจากเอกสาร (ทำเครื่องหมาย # ext) เพิ่มเพื่อรองรับข้อเสนอแนะของกรรมการ
เช่น การเลือกซื้อความคุ้มครองตอนรับรถ ลิงก์ลูกค้า เลขไมล์/น้ำมัน และลายเซ็นรับรถ/คืนรถ
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (Boolean, DateTime, Float, ForeignKey, Integer, Numeric,
                        String, Text, UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def now() -> datetime:
    return datetime.now()


class User(Base):  # D1
    __tablename__ = "users"
    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))  # admin | staff
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    staff: Mapped["Staff | None"] = relationship(back_populates="user", uselist=False)
    admin: Mapped["Admin | None"] = relationship(back_populates="user", uselist=False)


class Staff(Base):  # D2
    __tablename__ = "staff"
    staff_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), unique=True)
    employee_id: Mapped[str] = mapped_column(String(30), unique=True)
    position: Mapped[str] = mapped_column(String(50), default="พนักงานตรวจสภาพรถ")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    user: Mapped[User] = relationship(back_populates="staff")


class Admin(Base):  # D3
    __tablename__ = "admins"
    admin_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    user: Mapped[User] = relationship(back_populates="admin")


class Vehicle(Base):  # D4
    __tablename__ = "vehicles"
    vehicle_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    license_plate: Mapped[str] = mapped_column(String(20), unique=True)
    brand: Mapped[str] = mapped_column(String(50))
    model: Mapped[str] = mapped_column(String(50))
    year: Mapped[int] = mapped_column(Integer)
    color: Mapped[str] = mapped_column(String(30), default="")
    status: Mapped[str] = mapped_column(String(20), default="available")  # available|rented|maintenance
    daily_price: Mapped[float] = mapped_column(Numeric(10, 2), default=0)  # ext: ราคาเช่า/วัน สำหรับหน้าจองออนไลน์
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Customer(Base):  # D5
    __tablename__ = "customers"
    customer_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(20))
    email: Mapped[str] = mapped_column(String(120), default="")
    id_card: Mapped[str] = mapped_column(String(20), default="")
    driver_license: Mapped[str] = mapped_column(String(30), default="")  # ext (1.4.2)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Coverage(Base):  # D11
    __tablename__ = "coverage"
    coverage_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    type: Mapped[str] = mapped_column(String(30))  # none | cdw | scdw
    excess: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    daily_price: Mapped[float] = mapped_column(Numeric(10, 2), default=0)  # ext: ราคาซื้อ/วัน
    description: Mapped[str] = mapped_column(Text, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Rental(Base):  # D6
    __tablename__ = "rentals"
    rental_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.vehicle_id"))
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.customer_id"))
    coverage_id: Mapped[int | None] = mapped_column(ForeignKey("coverage.coverage_id"), nullable=True)  # ext
    start_date: Mapped[datetime] = mapped_column(DateTime)
    end_date: Mapped[datetime] = mapped_column(DateTime)
    # booked -> pre_inspected -> picked_up -> post_inspected -> closed
    status: Mapped[str] = mapped_column(String(20), default="booked")
    total_price: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    access_token: Mapped[str] = mapped_column(String(64), unique=True, index=True)  # ext: ลิงก์ลูกค้า
    insurance_decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # ext
    pickup_mileage: Mapped[int | None] = mapped_column(Integer, nullable=True)  # ext
    return_mileage: Mapped[int | None] = mapped_column(Integer, nullable=True)  # ext
    pickup_fuel: Mapped[int | None] = mapped_column(Integer, nullable=True)  # ext (%)
    return_fuel: Mapped[int | None] = mapped_column(Integer, nullable=True)  # ext (%)
    pickup_notes: Mapped[str] = mapped_column(Text, default="")  # ext
    return_notes: Mapped[str] = mapped_column(Text, default="")  # ext
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

    vehicle: Mapped[Vehicle] = relationship()
    customer: Mapped[Customer] = relationship()
    coverage: Mapped[Coverage | None] = relationship()
    images: Mapped[list["InspectionImage"]] = relationship(back_populates="rental", cascade="all, delete-orphan")
    reports: Mapped[list["InspectionReport"]] = relationship(back_populates="rental", cascade="all, delete-orphan")


class InspectionImage(Base):  # D7
    __tablename__ = "inspection_images"
    image_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rental_id: Mapped[int] = mapped_column(ForeignKey("rentals.rental_id", ondelete="CASCADE"), index=True)
    staff_id: Mapped[int | None] = mapped_column(ForeignKey("staff.staff_id"), nullable=True)
    inspection_type: Mapped[str] = mapped_column(String(20))  # pre | post
    image_url: Mapped[str] = mapped_column(String(255))
    image_type: Mapped[str] = mapped_column(String(30), default="original")  # original|aligned|annotated|dashboard
    angle: Mapped[str] = mapped_column(String(50))
    taken_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    quality_score: Mapped[float | None] = mapped_column(Float, nullable=True)  # ext (ER: คะแนนคุณภาพ)
    quality_note: Mapped[str] = mapped_column(String(200), default="")  # ext
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)  # ext
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)  # ext
    parent_image_id: Mapped[int | None] = mapped_column(ForeignKey("inspection_images.image_id"), nullable=True)  # ext
    alignment_score: Mapped[float | None] = mapped_column(Float, nullable=True)  # ext

    rental: Mapped[Rental] = relationship(back_populates="images")
    detections: Mapped[list["DamageDetection"]] = relationship(back_populates="image", cascade="all, delete-orphan")


class DamageDetection(Base):  # D8
    __tablename__ = "damage_detections"
    detection_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    image_id: Mapped[int] = mapped_column(ForeignKey("inspection_images.image_id", ondelete="CASCADE"), index=True)
    damage_type: Mapped[str] = mapped_column(String(50))
    bbox_x: Mapped[float] = mapped_column(Float)  # พิกัดบนภาพ (pixel) มุมซ้ายบน
    bbox_y: Mapped[float] = mapped_column(Float)
    bbox_width: Mapped[float] = mapped_column(Float)
    bbox_height: Mapped[float] = mapped_column(Float)
    confidence: Mapped[float] = mapped_column(Float)
    detected_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    width_mm: Mapped[float | None] = mapped_column(Float, nullable=True)  # ext: ขนาดรอย
    height_mm: Mapped[float | None] = mapped_column(Float, nullable=True)  # ext
    source: Mapped[str] = mapped_column(String(10), default="ai")  # ext: ai | staff
    is_rejected: Mapped[bool] = mapped_column(Boolean, default=False)  # ext: พนักงานปฏิเสธผล AI

    image: Mapped[InspectionImage] = relationship(back_populates="detections")


class DamageComparison(Base):  # D9
    __tablename__ = "damage_comparisons"
    comparison_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rental_id: Mapped[int] = mapped_column(ForeignKey("rentals.rental_id", ondelete="CASCADE"), index=True)  # ext
    pre_detection_id: Mapped[int | None] = mapped_column(ForeignKey("damage_detections.detection_id", ondelete="SET NULL"), nullable=True)
    post_detection_id: Mapped[int | None] = mapped_column(ForeignKey("damage_detections.detection_id", ondelete="SET NULL"), nullable=True)
    is_new_damage: Mapped[bool] = mapped_column(Boolean)
    damage_type: Mapped[str] = mapped_column(String(50))
    severity: Mapped[str] = mapped_column(String(30))
    description: Mapped[str] = mapped_column(Text, default="")
    angle: Mapped[str] = mapped_column(String(50), default="")  # ext
    iou: Mapped[float | None] = mapped_column(Float, nullable=True)  # ext
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

    pre_detection: Mapped[DamageDetection | None] = relationship(foreign_keys=[pre_detection_id])
    post_detection: Mapped[DamageDetection | None] = relationship(foreign_keys=[post_detection_id])
    assessment: Mapped["DamageAssessment | None"] = relationship(back_populates="comparison", uselist=False, cascade="all, delete-orphan")


class DamageReference(Base):  # D10
    __tablename__ = "damage_references"
    __table_args__ = (UniqueConstraint("damage_type", "severity"),)
    reference_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    damage_type: Mapped[str] = mapped_column(String(50))
    severity: Mapped[str] = mapped_column(String(30), default="moderate")  # ext: ราคาแยกตามระดับ (ภาพ 3.24)
    description: Mapped[str] = mapped_column(Text, default="")
    price_min: Mapped[float] = mapped_column(Numeric(10, 2))
    price_max: Mapped[float] = mapped_column(Numeric(10, 2))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)


class DamageAssessment(Base):  # D12
    __tablename__ = "damage_assessments"
    assessment_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    comparison_id: Mapped[int] = mapped_column(ForeignKey("damage_comparisons.comparison_id", ondelete="CASCADE"), unique=True)
    reference_id: Mapped[int | None] = mapped_column(ForeignKey("damage_references.reference_id"), nullable=True)
    coverage_id: Mapped[int | None] = mapped_column(ForeignKey("coverage.coverage_id"), nullable=True)
    estimated_cost: Mapped[float] = mapped_column(Numeric(10, 2))
    adjusted_cost: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)  # ext: พนักงานปรับแก้
    customer_responsibility: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending|confirmed|rejected
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

    comparison: Mapped[DamageComparison] = relationship(back_populates="assessment")
    reference: Mapped[DamageReference | None] = relationship()


class InspectionReport(Base):  # D13
    __tablename__ = "inspection_reports"
    report_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rental_id: Mapped[int] = mapped_column(ForeignKey("rentals.rental_id", ondelete="CASCADE"), index=True)
    report_type: Mapped[str] = mapped_column(String(20))  # ext: pickup | return
    summary: Mapped[str] = mapped_column(Text, default="")
    total_damage: Mapped[float] = mapped_column(Numeric(10, 2), default=0)  # ext
    customer_liability: Mapped[float] = mapped_column(Numeric(10, 2), default=0)  # ext
    file_url: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    status: Mapped[str] = mapped_column(String(30), default="draft")  # draft|pending_signature|signed
    confirmed_by_staff_id: Mapped[int | None] = mapped_column(ForeignKey("staff.staff_id"), nullable=True)  # ext
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # ext

    rental: Mapped[Rental] = relationship(back_populates="reports")
    signature: Mapped["Signature | None"] = relationship(back_populates="report", uselist=False, cascade="all, delete-orphan")


class Signature(Base):  # D14
    __tablename__ = "signatures"
    signature_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("inspection_reports.report_id", ondelete="CASCADE"), unique=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.customer_id"))
    signer_name: Mapped[str] = mapped_column(String(100), default="")  # ext
    signature_data: Mapped[str] = mapped_column(Text)  # data:image/png;base64,...
    ip_address: Mapped[str] = mapped_column(String(45), default="")
    user_agent: Mapped[str] = mapped_column(String(255), default="")  # ext
    signed_at: Mapped[datetime] = mapped_column(DateTime, default=now)

    report: Mapped[InspectionReport] = relationship(back_populates="signature")
