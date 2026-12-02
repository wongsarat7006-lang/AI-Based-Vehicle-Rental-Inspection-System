"""Unit test ล้วนสำหรับ app/ai/severity.py (ไม่ต้องมี DB/app, ไม่มีมาก่อนเลย)

    cd backend && pytest -q
"""
from app.ai import severity


def test_mm_per_px_uses_configured_view_width():
    w = severity.settings.VIEW_WIDTH_MM
    assert severity.mm_per_px(1200) == w / 1200
    assert severity.mm_per_px(0) == w  # กันหารด้วยศูนย์ (max(1, img_w))


def test_measure_scales_by_mm_per_px():
    k = severity.mm_per_px(1200)
    assert severity.measure(50, 20, 1200) == (round(50 * k, 1), round(20 * k, 1))


def test_classify_dent_boundaries():
    # dent วัดด้วยเส้นผ่านศูนย์กลาง (w+h)/2 เกณฑ์ minor<50, moderate<150
    assert severity.classify("dent", 49, 49)[0] == "minor"
    assert severity.classify("dent", 50, 50)[0] == "moderate"
    assert severity.classify("dent", 149, 149)[0] == "moderate"
    assert severity.classify("dent", 150, 150)[0] == "severe"


def test_classify_scratch_boundaries():
    # scratch วัดด้วยความยาว (ใช้ max เมื่อรอยเรียวมาก) เกณฑ์ minor<100, moderate<300
    assert severity.classify("scratch", 99, 1)[0] == "minor"
    assert severity.classify("scratch", 100, 1)[0] == "moderate"
    assert severity.classify("scratch", 299, 1)[0] == "moderate"
    assert severity.classify("scratch", 300, 1)[0] == "severe"


def test_classify_unknown_type_falls_back_to_default_thresholds():
    sev, size = severity.classify("unknown_type", 50, 50)
    assert sev == "moderate" and size == 50


def test_describe_formats_by_metric():
    assert "ยาวประมาณ" in severity.describe("scratch", 100, 1)
    assert "Ø" in severity.describe("dent", 50, 50)
