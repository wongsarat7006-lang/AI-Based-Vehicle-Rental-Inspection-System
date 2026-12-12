from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..ai import pricing
from . import diagram
from ..config import ANGLE_CODES, DAMAGE_TYPES, SEVERITIES, STANDARD_ANGLES, settings


def file_url(u: str | None) -> str | None:
    if not u:
        return u
    return settings.PUBLIC_BASE_URL + u if u.startswith("/files/") else u


def num(x) -> float:
    return float(x) if x is not None else 0.0


def vehicle(v: m.Vehicle) -> dict:
    return {"vehicle_id": v.vehicle_id, "license_plate": v.license_plate, "brand": v.brand, "model": v.model,
            "year": v.year, "color": v.color, "status": v.status, "daily_price": num(v.daily_price), "created_at": v.created_at}


def customer(c: m.Customer, mask: bool = False) -> dict:
    d = {"customer_id": c.customer_id, "name": c.name, "phone": c.phone, "email": c.email,
         "id_card": c.id_card, "driver_license": c.driver_license, "created_at": c.created_at}
    if mask:  # หน้าลูกค้า: ปิดข้อมูลส่วนบุคคลบางส่วน
        d["id_card"] = ("*" * max(0, len(c.id_card) - 4) + c.id_card[-4:]) if c.id_card else ""
        d["driver_license"] = ""
    return d


def coverage(c: m.Coverage | None) -> dict | None:
    if c is None:
        return None
    return {"coverage_id": c.coverage_id, "name": c.name, "type": c.type, "excess": num(c.excess),
            "daily_price": num(c.daily_price), "description": c.description, "is_active": c.is_active}


def reference(r: m.DamageReference) -> dict:
    return {"reference_id": r.reference_id, "damage_type": r.damage_type, "damage_label": DAMAGE_TYPES.get(r.damage_type),
            "severity": r.severity, "severity_label": SEVERITIES.get(r.severity), "description": r.description,
            "price_min": num(r.price_min), "price_max": num(r.price_max), "updated_at": r.updated_at}


def detection(d: m.DamageDetection) -> dict:
    return {"detection_id": d.detection_id, "damage_type": d.damage_type, "damage_label": DAMAGE_TYPES.get(d.damage_type),
            "bbox": [d.bbox_x, d.bbox_y, d.bbox_width, d.bbox_height], "confidence": d.confidence,
            "width_mm": d.width_mm, "height_mm": d.height_mm, "source": d.source, "is_rejected": d.is_rejected}


def image(i: m.InspectionImage) -> dict:
    return {"image_id": i.image_id, "phase": i.inspection_type, "angle": i.angle, "image_type": i.image_type,
            "url": file_url(i.image_url), "width": i.width, "height": i.height, "quality_score": i.quality_score,
            "quality_note": i.quality_note, "alignment_score": i.alignment_score, "taken_at": i.taken_at,
            "detections": [detection(d) for d in i.detections]}


def report(r: m.InspectionReport) -> dict:
    s = r.signature
    return {"report_id": r.report_id, "report_type": r.report_type, "status": r.status, "summary": r.summary,
            "total_damage": num(r.total_damage), "customer_liability": num(r.customer_liability),
            "created_at": r.created_at, "confirmed_at": r.confirmed_at,
            "pdf_url": f"{settings.PUBLIC_BASE_URL}/api/public/{r.rental.access_token}/reports/{r.report_type}.pdf",
            "signature": {"signer_name": s.signer_name, "signed_at": s.signed_at, "ip_address": s.ip_address,
                          "signature_data": s.signature_data} if s else None}


def rental_brief(r: m.Rental) -> dict:
    return {"rental_id": r.rental_id, "status": r.status, "start_date": r.start_date, "end_date": r.end_date,
            "total_price": num(r.total_price), "vehicle": vehicle(r.vehicle), "customer": customer(r.customer),
            "coverage": coverage(r.coverage), "access_token": r.access_token,
            "customer_link": f"{settings.WEB_BASE_URL}/c/{r.access_token}", "created_at": r.created_at}


def comparisons(db: Session, r: m.Rental) -> tuple[list[dict], pricing.Liability | None]:
    rows = db.scalars(select(m.DamageComparison).where(m.DamageComparison.rental_id == r.rental_id)
                      .order_by(m.DamageComparison.comparison_id)).all()
    out, costs = [], []
    for c in rows:
        a = c.assessment
        item = {"comparison_id": c.comparison_id, "angle": c.angle, "is_new_damage": c.is_new_damage,
                "damage_type": c.damage_type, "damage_label": DAMAGE_TYPES.get(c.damage_type), "severity": c.severity,
                "severity_label": SEVERITIES.get(c.severity), "description": c.description, "iou": c.iou,
                "post_detection": detection(c.post_detection) if c.post_detection else None,
                "pre_detection": detection(c.pre_detection) if c.pre_detection else None,
                "assessment": None}
        if a:
            ref = a.reference
            item["assessment"] = {"assessment_id": a.assessment_id, "estimated_cost": num(a.estimated_cost),
                                  "adjusted_cost": num(a.adjusted_cost) if a.adjusted_cost is not None else None,
                                  "customer_responsibility": num(a.customer_responsibility), "status": a.status,
                                  "reference": reference(ref) if ref else None}
            if a.status != "rejected" and c.is_new_damage:
                costs.append(num(a.adjusted_cost) if a.adjusted_cost is not None else num(a.estimated_cost))
        out.append(item)
    lia = None
    if rows:
        cov = r.coverage
        lia = pricing.liability(costs, cov.type if cov else None, num(cov.excess) if cov else None, cov.name if cov else "")
    return out, lia


def rental_detail(db: Session, r: m.Rental, for_customer: bool = False) -> dict:
    d = rental_brief(r)
    if for_customer:
        d["customer"] = customer(r.customer, mask=True)
        d.pop("access_token", None)
    d.update({"pickup_mileage": r.pickup_mileage, "return_mileage": r.return_mileage, "pickup_fuel": r.pickup_fuel,
              "return_fuel": r.return_fuel, "pickup_notes": r.pickup_notes, "return_notes": r.return_notes,
              "insurance_decided_at": r.insurance_decided_at})
    imgs = {"pre": {}, "post": {}, "aligned": {}, "annotated": {}}
    for i in r.images:
        if i.image_type == "original":
            imgs[i.inspection_type][i.angle] = image(i)
        elif i.image_type in ("aligned", "annotated"):
            imgs[i.image_type][i.angle] = image(i)
    d["images"] = imgs
    d["angles"] = STANDARD_ANGLES
    d["progress"] = {p: sum(1 for a in ANGLE_CODES if a in imgs[p]) for p in ("pre", "post")}
    comps, lia = comparisons(db, r)
    d["comparisons"] = comps
    d["liability"] = {"total_damage": lia.total_damage, "customer_pays": lia.customer_pays, "covered": lia.covered,
                      "rule": lia.rule, "steps": lia.steps} if lia else None
    d["reports"] = {rp.report_type: report(rp) for rp in r.reports}
    d["diagram"] = diagram_markers(db, r)
    return d


def diagram_markers(db: Session, r: m.Rental) -> dict:
    """จุดบนแผนผังรถ: baseline = รอยเดิมตอนรับรถ, new/existing = ผลเปรียบเทียบตอนคืนรถ"""
    baseline, new, existing = [], [], []
    for i in r.images:
        if i.inspection_type == "pre" and i.image_type == "original":
            for d in i.detections:
                if not d.is_rejected:
                    baseline.append(diagram.marker(d, i.angle, i.width, i.height, label=DAMAGE_TYPES.get(d.damage_type)))
    rows = db.scalars(select(m.DamageComparison).where(m.DamageComparison.rental_id == r.rental_id)
                      .order_by(m.DamageComparison.comparison_id)).all()
    n = 0
    for c in rows:
        d = c.post_detection
        if d is None or (c.assessment and c.assessment.status == "rejected"):
            continue
        img = d.image
        if c.is_new_damage:
            n += 1
            new.append(diagram.marker(d, c.angle, img.width, img.height, no=n, comparison_id=c.comparison_id,
                                      label=DAMAGE_TYPES.get(c.damage_type), severity=c.severity))
        else:
            existing.append(diagram.marker(d, c.angle, img.width, img.height, label=DAMAGE_TYPES.get(c.damage_type)))
    return {"baseline": baseline, "new": new, "existing": existing}
