"""สร้างรายงานการตรวจสภาพรถเป็น PDF (ภาษาไทย ฟอนต์ Sarabun)"""
from __future__ import annotations

import base64
import io
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.shapes import Circle, Drawing, Rect, String
from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

from .. import models as m
from ..config import DAMAGE_TYPES, STANDARD_ANGLES
from ..ai import pricing
from . import storage
from .pipeline import severity_label

FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"
pdfmetrics.registerFont(TTFont("Sarabun", str(FONT_DIR / "Sarabun-Regular.ttf")))
pdfmetrics.registerFont(TTFont("Sarabun-Bold", str(FONT_DIR / "Sarabun-Bold.ttf")))
from reportlab.lib.fonts import addMapping  # noqa: E402

addMapping("Sarabun", 0, 0, "Sarabun")
addMapping("Sarabun", 1, 0, "Sarabun-Bold")

ANGLE_LABEL = {a["code"]: a["label"] for a in STANDARD_ANGLES}
S = {
    "t": ParagraphStyle("t", fontName="Sarabun-Bold", fontSize=17, leading=22, alignment=TA_CENTER),
    "h": ParagraphStyle("h", fontName="Sarabun-Bold", fontSize=13, leading=18, spaceBefore=8, spaceAfter=4,
                        textColor=colors.HexColor("#1e3a8a")),
    "n": ParagraphStyle("n", fontName="Sarabun", fontSize=10.5, leading=15),
    "s": ParagraphStyle("s", fontName="Sarabun", fontSize=9, leading=12, textColor=colors.HexColor("#555555")),
    "c": ParagraphStyle("c", fontName="Sarabun", fontSize=9.5, leading=13),
}


def _p(t, st="n"):
    return Paragraph(str(t), S[st])


def _img(url: str, w: float, h: float):
    try:
        data = storage.load_bytes(url)
        return Image(io.BytesIO(data), width=w, height=h, kind="proportional")
    except Exception:
        return _p("(ไม่พบภาพ)", "s")


def _fmt_dt(d: datetime | None) -> str:
    return d.strftime("%d/%m/%Y %H:%M") if d else "-"


def car_drawing(markers: dict, mode: str, scale: float = 0.55) -> Drawing:
    """แผนผังรถมองจากด้านบน (พิกัดเดียวกับเว็บ: app/services/diagram.py)"""
    Wd, Hd = 212, 372
    d = Drawing(Wd * scale, Hd * scale)
    d.scale(scale, scale)
    f = lambda y: Hd - 6 - y  # แกน y ของ PDF กลับด้าน
    off = 6
    for x, y in ((30, 62), (158, 62), (30, 262), (158, 262)):
        d.add(Rect(x + off, f(y + 36), 12, 36, rx=4, ry=4, fillColor=colors.HexColor("#334155"), strokeColor=None))
    d.add(Rect(40 + off, f(340), 120, 320, rx=26, ry=26, fillColor=colors.HexColor("#f8fafc"),
               strokeColor=colors.HexColor("#64748b"), strokeWidth=2))
    d.add(Rect(60 + off, f(132), 80, 30, rx=8, ry=8, fillColor=colors.HexColor("#cbd5e1"), strokeColor=None))
    d.add(Rect(64 + off, f(246), 72, 110, rx=10, ry=10, fillColor=colors.HexColor("#e2e8f0"), strokeColor=None))
    d.add(Rect(60 + off, f(280), 80, 28, rx=8, ry=8, fillColor=colors.HexColor("#cbd5e1"), strokeColor=None))
    d.add(String(100 + off, f(62), "FRONT", fontName="Sarabun-Bold", fontSize=10, textAnchor="middle",
                 fillColor=colors.HexColor("#94a3b8")))
    grey = markers.get("baseline" if mode == "pickup" else "existing", [])
    for m_ in grey:
        d.add(Circle(m_["x"] + off, f(m_["y"]), 5, fillColor=colors.HexColor("#f59e0b" if mode == "pickup" else "#94a3b8"),
                     strokeColor=colors.white, strokeWidth=1.5))
    if mode == "return":
        sev = {"minor": "#f59e0b", "moderate": "#f97316", "severe": "#dc2626"}
        for m_ in markers.get("new", []):
            d.add(Circle(m_["x"] + off, f(m_["y"]), 9, fillColor=colors.HexColor(sev.get(m_.get("severity"), "#dc2626")),
                         strokeColor=colors.white, strokeWidth=2))
            d.add(String(m_["x"] + off, f(m_["y"]) - 3.5, str(m_["no"]), fontName="Sarabun-Bold", fontSize=10,
                         textAnchor="middle", fillColor=colors.white))
    return d


def _pair(a, b, unit: str, both: bool) -> str:
    f = lambda v: "-" if v is None else f"{v:,}{unit}"
    return f"{f(a)} ถึง {f(b)}" if both else f(a)


def _grid(data, widths, header=True):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("FONTNAME", (0, 0), (-1, -1), "Sarabun"), ("FONTSIZE", (0, 0), (-1, -1), 9.5),
          ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
    if header:
        st += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e0e7ff")), ("FONTNAME", (0, 0), (-1, 0), "Sarabun-Bold")]
    t.setStyle(TableStyle(st))
    return t


def build_pdf(rental: m.Rental, report: m.InspectionReport, liability: pricing.Liability | None) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm,
                            topMargin=14 * mm, bottomMargin=14 * mm,
                            title=f"Inspection Report #{report.report_id}")
    W = A4[0] - 32 * mm
    v, c, cov = rental.vehicle, rental.customer, rental.coverage
    is_return = report.report_type == "return"
    el = [_p("รายงานการตรวจสภาพรถเช่า" + (" (คืนรถ)" if is_return else " (รับรถ)"), "t"),
          _p(f"เลขที่รายงาน R-{report.report_id:05d} · สัญญาเช่า #{rental.rental_id} · ออกเมื่อ {_fmt_dt(report.created_at)}", "s"),
          Spacer(1, 4)]

    info = [
        [_p("<b>รถ</b>"), _p(f"{v.brand} {v.model} ({v.year}) สี{v.color or '-'}"), _p("<b>ทะเบียน</b>"), _p(v.license_plate)],
        [_p("<b>ผู้เช่า</b>"), _p(c.name), _p("<b>โทร</b>"), _p(c.phone)],
        [_p("<b>รับรถ</b>"), _p(_fmt_dt(rental.start_date)), _p("<b>คืนรถ</b>"), _p(_fmt_dt(rental.end_date))],
        [_p("<b>เลขไมล์</b>"), _p(_pair(rental.pickup_mileage, rental.return_mileage, " กม.", is_return)),
         _p("<b>น้ำมัน/แบต</b>"), _p(_pair(rental.pickup_fuel, rental.return_fuel, "%", is_return))],
        [_p("<b>ความคุ้มครอง</b>"), _p(cov.name if cov else "ไม่ซื้อความคุ้มครอง"), _p("<b>Excess</b>"),
         _p(f"{float(cov.excess):,.0f} บาท" if cov and cov.type != "none" else "-")],
    ]
    el.append(_grid(info, [28 * mm, W / 2 - 28 * mm, 24 * mm, W / 2 - 24 * mm], header=False))

    if is_return:
        comps = [cp for cp in _comparisons(rental) if cp.is_new_damage]
        el.append(_p("รายการความเสียหายที่เกิดขึ้นใหม่", "h"))
        dg = car_drawing(_markers(rental), "return")
        legend = _p("<b>ตำแหน่งบนตัวรถ</b><br/>วงกลมตัวเลข = รอยใหม่ (ลำดับตรงกับตาราง)<br/>"
                    "สีเหลือง/ส้ม/แดง = ระดับเล็กน้อย/ปานกลาง/รุนแรง<br/>วงกลมสีเทา = รอยเดิมก่อนเช่า (ไม่คิดเงิน)", "c")
        t = Table([[dg, legend]], colWidths=[dg.width + 8, W - dg.width - 8])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        el.append(t)
        el.append(Spacer(1, 4))
        if comps:
            rows = [["#", "จุด", "ประเภท", "ระดับ", "ขนาด", "ค่าเสียหาย", "ผู้เช่ารับผิดชอบ"]]
            comps = [cp for cp in comps if not (cp.assessment and cp.assessment.status == "rejected")]
            for i, cp in enumerate(comps, 1):
                a = cp.assessment
                d = cp.post_detection
                cost = float(a.adjusted_cost if a and a.adjusted_cost is not None else (a.estimated_cost if a else 0))
                rows.append([str(i), _p(ANGLE_LABEL.get(cp.angle, cp.angle), "c"),
                             _p(DAMAGE_TYPES.get(cp.damage_type, cp.damage_type), "c"), _p(severity_label(cp.severity), "c"),
                             _p(f"{d.width_mm:.0f}×{d.height_mm:.0f} มม." if d and d.width_mm else "-", "c"),
                             f"{cost:,.0f}", f"{float(a.customer_responsibility if a else 0):,.0f}"])
            el.append(_grid(rows, [8 * mm, 26 * mm, 26 * mm, 20 * mm, 30 * mm, 28 * mm, W - 138 * mm]))
        else:
            el.append(_p("ไม่พบความเสียหายใหม่เมื่อเทียบกับภาพก่อนเช่า"))
        if liability:
            el.append(_p("การคำนวณจำนวนเงินที่แนะนำให้ผู้เช่ารับผิดชอบ", "h"))
            for s in liability.steps:
                el.append(_p("• " + s))
            el.append(_p(f"<b>ยอดที่ผู้เช่ารับผิดชอบ: {float(report.customer_liability):,.2f} บาท</b>"))
            el.append(_p("หมายเหตุ: เป็นการประเมินเบื้องต้นตามเกณฑ์ราคาอ้างอิงของผู้ให้บริการ "
                         "ผ่านการตรวจสอบโดยพนักงานแล้ว ไม่ใช่การพิจารณาสินไหมของบริษัทประกันภัย", "s"))
        # ภาพเปรียบเทียบ
        el.append(_p("หลักฐานภาพเปรียบเทียบ ก่อนเช่า / หลังคืนรถ", "h"))
        pre = {i.angle: i for i in rental.images if i.inspection_type == "pre" and i.image_type == "original"}
        ann = {i.angle: i for i in rental.images if i.inspection_type == "post" and i.image_type == "annotated"}
        for a in STANDARD_ANGLES:
            code = a["code"]
            if code not in ann:
                continue
            row = [[_p(f"<b>{a['label']}</b> – ก่อนเช่า", "c"), _p("หลังคืนรถ (กรอบแดง = ความเสียหายใหม่)", "c")],
                   [_img(pre[code].image_url, W / 2 - 4, 58 * mm) if code in pre else _p("-"),
                    _img(ann[code].image_url, W / 2 - 4, 58 * mm)]]
            el.append(KeepTogether(_grid(row, [W / 2, W / 2], header=False)))
            el.append(Spacer(1, 3))
    else:
        el.append(_p("สภาพรถก่อนส่งมอบ (ร่องรอยเดิมที่ระบบบันทึกไว้)", "h"))
        dg = car_drawing(_markers(rental), "pickup", 0.42)
        t = Table([[dg, _p("<b>ตำแหน่งร่องรอยเดิม</b><br/>จุดสีเหลือง = ร่องรอยที่มีอยู่ก่อนส่งมอบ ผู้เช่าไม่ต้องรับผิดชอบ", "c")]],
                  colWidths=[dg.width + 8, W - dg.width - 8])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        el.append(t)
        pre = [i for i in rental.images if i.inspection_type == "pre" and i.image_type == "original"]
        rows = [["จุด", "ร่องรอยเดิมที่ตรวจพบ", "คุณภาพภาพ"]]
        for i in sorted(pre, key=lambda x: [a["code"] for a in STANDARD_ANGLES].index(x.angle) if x.angle in ANGLE_LABEL else 99):
            ds = [d for d in i.detections if not d.is_rejected]
            txt = ", ".join(f"{DAMAGE_TYPES.get(d.damage_type, d.damage_type)} ({d.width_mm:.0f}×{d.height_mm:.0f} มม.)" for d in ds) or "ไม่พบ"
            rows.append([_p(ANGLE_LABEL.get(i.angle, i.angle), "c"), _p(txt, "c"), f"{(i.quality_score or 0) * 100:.0f}%"])
        el.append(_grid(rows, [30 * mm, W - 55 * mm, 25 * mm]))
        el.append(Spacer(1, 4))
        cells, line = [], []
        for i in pre:
            line.append([_img(i.image_url, W / 4 - 6, 32 * mm), _p(ANGLE_LABEL.get(i.angle, i.angle), "s")])
            if len(line) == 4:
                cells.append(line)
                line = []
        if line:
            cells.append(line + [""] * (4 - len(line)))
        if cells:
            t = Table(cells, colWidths=[W / 4] * 4)
            t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
            el.append(t)

    # ลายเซ็น
    el.append(_p("การรับทราบและยืนยันของผู้เช่า", "h"))
    sig = report.signature
    if sig:
        try:
            raw = base64.b64decode(sig.signature_data.split(",", 1)[-1])
            sig_img = Image(io.BytesIO(raw), width=60 * mm, height=22 * mm, kind="proportional")
        except Exception:
            sig_img = _p("(ลายเซ็น)")
        el.append(_grid([[sig_img, _p(f"ลงนามโดย: {sig.signer_name or c.name}<br/>วันเวลา: {_fmt_dt(sig.signed_at)}"
                                      f"<br/>IP: {sig.ip_address}")]], [70 * mm, W - 70 * mm], header=False))
    else:
        el.append(_p("ยังไม่ได้ลงลายมือชื่อ", "s"))
    doc.build(el)
    return buf.getvalue()


def _markers(rental: m.Rental) -> dict:
    from sqlalchemy.orm import object_session

    from .serialize import diagram_markers
    return diagram_markers(object_session(rental), rental)


def _comparisons(rental: m.Rental) -> list[m.DamageComparison]:
    from sqlalchemy import select
    from sqlalchemy.orm import object_session

    db = object_session(rental)
    return list(db.scalars(select(m.DamageComparison).where(m.DamageComparison.rental_id == rental.rental_id)
                           .order_by(m.DamageComparison.comparison_id)).all())
