"""ทดสอบ flow ทั้งระบบด้วยภาพสังเคราะห์ (ใช้ DemoDetector ถ้าไม่มีโมเดล)

    cd backend && pytest -q
"""
import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["STORAGE_DIR"] = f"{_tmp}/storage"
os.environ["MODEL_PATH"] = f"{_tmp}/none.pt"  # บังคับใช้ demo detector
os.environ["FRAMING_CHECK"] = "0"

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.ai import pricing  # noqa: E402
from app.ai.alignment import align  # noqa: E402
from app.ai.detector import Detection, normalize_class  # noqa: E402
from app.ai.matching import iou, match  # noqa: E402
from app.config import ANGLE_CODES  # noqa: E402
from app.main import app  # noqa: E402
from scripts.seed import run as seed  # noqa: E402

SIG = "data:image/png;base64," + "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="


def car_scene(seed_: int = 0) -> np.ndarray:
    """ภาพจำลอง 'ตัวรถ' ที่มีพื้นผิวพอให้ ORB หา keypoint ได้"""
    rng = np.random.default_rng(seed_)
    img = np.full((720, 960, 3), 200, np.uint8)
    for _ in range(140):
        x, y = rng.integers(0, 960), rng.integers(0, 720)
        c = tuple(int(v) for v in rng.integers(150, 230, 3))
        cv2.rectangle(img, (int(x), int(y)), (int(x + rng.integers(20, 80)), int(y + rng.integers(20, 80))), c, -1)
    img = cv2.GaussianBlur(img, (5, 5), 0)
    return img


def jpg(img) -> bytes:
    return cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tobytes()


def test_units():
    assert normalize_class("Glass Shatter") == "glass_shatter"
    assert normalize_class("tire_flat") is None
    assert abs(iou((0, 0, 10, 10), (5, 0, 15, 10)) - 1 / 3) < 1e-6
    pre = [Detection("scratch", 100, 100, 50, 10, 0.9)]
    post = [Detection("scratch", 104, 102, 50, 10, 0.8), Detection("dent", 500, 400, 40, 40, 0.7)]
    res = match(pre, post, 960, 720)
    assert res[0].is_new is False and res[1].is_new is True
    lia = pricing.liability([3000, 4000], "cdw", 5000)
    assert lia.customer_pays == 5000 and lia.covered == 2000
    assert pricing.liability([3000], "cdw", 5000).customer_pays == 3000
    assert pricing.liability([3000], None, None).customer_pays == 3000
    assert pricing.liability([3000], "scdw", 0).customer_pays == 0


def test_alignment_recovers_shift():
    a = car_scene(1)
    M = np.float32([[1, 0, 25], [0, 1, -15]])
    b = cv2.warpAffine(a, M, (960, 720), borderMode=cv2.BORDER_REPLICATE)
    r = align(a, b)
    assert r.score > 0.3
    err = np.abs(r.aligned[100:600, 100:850].astype(int) - a[100:600, 100:850].astype(int)).mean()
    assert err < 8, err


def test_full_flow():
    seed(reset=True)
    c = TestClient(app)
    tok = c.post("/api/auth/login", json={"email": "staff@vris.local", "password": "staff1234"}).json()["access_token"]
    H = {"Authorization": f"Bearer {tok}"}
    jobs = c.get("/api/staff/jobs", headers=H).json()
    rid = jobs["items"][0]["rental_id"]

    base = {a: car_scene(i + 10) for i, a in enumerate(ANGLE_CODES)}
    # ภาพก่อนเช่า (มุม front มีรอยเดิม 1 จุด)
    cv2.line(base["front"], (200, 200), (330, 215), (40, 40, 40), 4)
    for a in ANGLE_CODES:
        r = c.post(f"/api/rentals/{rid}/images", headers=H, data={"phase": "pre", "angle": a},
                   files={"file": ("x.jpg", jpg(base[a]), "image/jpeg")})
        assert r.status_code == 200, r.text
    r = c.post(f"/api/rentals/{rid}/pre/complete", headers=H, json={"mileage": 12000, "fuel": 100})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]

    # ลูกค้า: ต้องเลือกประกันก่อนเซ็น
    r = c.post(f"/api/public/{token}/sign", json={"report_type": "pickup", "signer_name": "x", "signature_data": SIG, "accept": True})
    assert r.status_code == 400
    pub = c.get(f"/api/public/{token}").json()
    cdw = next(o for o in pub["coverage_options"] if o["type"] == "cdw")
    assert c.post(f"/api/public/{token}/coverage", json={"coverage_id": cdw["coverage_id"]}).status_code == 200
    r = c.post(f"/api/public/{token}/sign", json={"report_type": "pickup", "signer_name": "วีรกร", "signature_data": SIG, "accept": True})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "picked_up"

    # คืนรถ: ภาพเลื่อนเล็กน้อย + รอยใหม่ที่มุม left
    for a in ANGLE_CODES:
        img = cv2.warpAffine(base[a], np.float32([[1, 0, 12], [0, 1, 8]]), (960, 720), borderMode=cv2.BORDER_REPLICATE)
        if a == "left":
            cv2.circle(img, (600, 400), 28, (30, 30, 30), -1)
        r = c.post(f"/api/rentals/{rid}/images", headers=H, data={"phase": "post", "angle": a},
                   files={"file": ("x.jpg", jpg(img), "image/jpeg")})
        assert r.status_code == 200, r.text
    r = c.post(f"/api/rentals/{rid}/post/process", headers=H, json={"mileage": 12450, "fuel": 80})
    assert r.status_code == 200, r.text
    data = r.json()
    new = [x for x in data["rental"]["comparisons"] if x["is_new_damage"]]
    assert any(x["angle"] == "left" for x in new), data["summary"]
    assert not any(x["angle"] == "front" and x["is_new_damage"] for x in data["rental"]["comparisons"]), data["summary"]

    # พนักงานเพิ่มความเสียหายที่ AI พลาด -> คิดราคาอัตโนมัติ และไม่หายเมื่อกดประมวลผลซ้ำ
    before = data["rental"]["liability"]["total_damage"]
    r = c.post(f"/api/rentals/{rid}/comparisons", headers=H,
               json={"angle": "rear", "damage_type": "dent", "bbox": [300, 300, 60, 60]})
    assert r.status_code == 200, r.text
    man = [x for x in r.json()["comparisons"] if x["post_detection"] and x["post_detection"]["source"] == "staff"]
    assert len(man) == 1 and man[0]["is_new_damage"] and man[0]["assessment"]["estimated_cost"] > 0
    assert r.json()["liability"]["total_damage"] > before
    r = c.post(f"/api/rentals/{rid}/post/process", headers=H, json={"mileage": 12450, "fuel": 80})
    man = [x for x in r.json()["rental"]["comparisons"] if x["post_detection"] and x["post_detection"]["source"] == "staff"]
    assert len(man) == 1 and man[0]["angle"] == "rear"
    r = c.delete(f"/api/comparisons/{man[0]['comparison_id']}", headers=H)
    assert r.status_code == 200 and r.json()["liability"]["total_damage"] == before
    ai_comp = r.json()["comparisons"][0]["comparison_id"]
    assert c.delete(f"/api/comparisons/{ai_comp}", headers=H).status_code == 400

    r = c.post(f"/api/rentals/{rid}/post/confirm", headers=H)
    assert r.status_code == 200, r.text
    rep = r.json()["reports"]["return"]
    assert rep["status"] == "pending_signature"
    assert rep["customer_liability"] <= 5000

    pdf = c.get(f"/api/public/{token}/reports/return.pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    r = c.post(f"/api/public/{token}/sign", json={"report_type": "return", "signer_name": "วีรกร", "signature_data": SIG, "accept": True})
    assert r.status_code == 200 and r.json()["status"] == "closed"

    atok = c.post("/api/auth/login", json={"email": "admin@vris.local", "password": "admin1234"}).json()["access_token"]
    st = c.get("/api/admin/stats", headers={"Authorization": f"Bearer {atok}"}).json()
    assert st["new_damages"] >= 1


def test_staff_can_reclassify():
    c = TestClient(app)
    tok = c.post("/api/auth/login", json={"email": "staff@vris.local", "password": "staff1234"}).json()["access_token"]
    H = {"Authorization": f"Bearer {tok}"}
    d = c.get("/api/rentals/1", headers=H).json()
    new = [x for x in d["comparisons"] if x["is_new_damage"]]
    assert new
    d2 = c.patch(f"/api/comparisons/{new[0]['comparison_id']}", headers=H, json={"is_new_damage": False}).json()
    assert d2["liability"]["total_damage"] == round(d["liability"]["total_damage"] - (new[0]["assessment"]["adjusted_cost"] or new[0]["assessment"]["estimated_cost"]), 2)


def test_admin_users_and_guards():
    c = TestClient(app)
    atok = c.post("/api/auth/login", json={"email": "admin@vris.local", "password": "admin1234"}).json()["access_token"]
    A = {"Authorization": f"Bearer {atok}"}
    body = {"name": "สมชาย", "email": "somchai@vris.local", "password": "pass1234", "role": "staff"}
    uid = c.post("/api/users", headers=A, json=body).json()["user_id"]
    assert c.post("/api/users", headers=A, json=body).status_code == 409          # อีเมลซ้ำ
    assert c.post("/api/auth/login", json={"email": body["email"], "password": "pass1234"}).status_code == 200
    assert c.patch(f"/api/users/{uid}", headers=A, json={"is_active": False}).status_code == 200
    assert c.post("/api/auth/login", json={"email": body["email"], "password": "pass1234"}).status_code == 401
    me = c.get("/api/auth/me", headers=A).json()["user_id"]
    assert c.patch(f"/api/users/{me}", headers=A, json={"is_active": False}).status_code == 400
    # สัญญาที่ปิดงานแล้วลบไม่ได้ / รถที่มีประวัติเช่าลบไม่ได้
    assert c.delete("/api/rentals/1", headers=A).status_code == 409
    vid = c.get("/api/rentals/1", headers=A).json()["vehicle"]["vehicle_id"]
    assert c.delete(f"/api/vehicles/{vid}", headers=A).status_code == 409


def test_framing_rules():
    from app.ai.framing import evaluate
    W, H = 1600, 1200
    assert evaluate("left", (100, 400, 1500, 900), W, H).ok              # ด้านข้าง ยาว เต็มกรอบ
    r = evaluate("left", (450, 300, 1150, 950), W, H)                     # สัดส่วนแคบ = หน้ารถ
    assert not r.ok and any("ด้านข้าง" in n for n in r.notes)
    assert evaluate("front", (350, 300, 1250, 950), W, H).ok
    assert not evaluate("front", (100, 450, 1500, 900), W, H).ok          # ยาวเกิน = ด้านข้าง
    assert not evaluate("rear", (700, 500, 1000, 700), W, H).ok           # รถเล็กเกินไป
    assert not evaluate("front_left", None, W, H).ok                     # ไม่พบรถ
    assert "แนวนอน" in evaluate("front", (100, 300, 1100, 1200), 1200, 1600).notes[0]


def test_framing_redness_catches_front_rear_swap():
    """สัดส่วนรถ หน้า/หลัง คล้ายกันจนแยกไม่ได้จากกรอบเพียวๆ ต้องใช้สี (ไฟท้ายแดง) มาแยกเพิ่ม"""
    from app.ai.framing import evaluate
    W, H = 1600, 1200
    box = (350, 300, 1250, 950)  # สัดส่วนผ่านเกณฑ์หน้า/หลังทั่วไป
    assert evaluate("front", box, W, H, redness=0.01).ok                  # หน้ารถ ไม่มีสีแดง: ปกติ
    r = evaluate("front", box, W, H, redness=0.2)                         # หน้ารถ แต่มีสีแดงเพียบ = ผิด
    assert not r.ok and any("ด้านหลังแทนที่จะเป็นด้านหน้า" in n for n in r.notes)
    assert evaluate("rear", box, W, H, redness=0.05).ok                   # ท้ายรถ มีสีแดง: ปกติ
    r = evaluate("rear", box, W, H, redness=0.0)                          # ท้ายรถ แต่ไม่มีสีแดงเลย = ผิด
    assert not r.ok and any("ด้านหน้าแทนที่จะเป็นด้านหลัง" in n for n in r.notes)
