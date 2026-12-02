"""เทสเคสยืนยันตัวตน/สิทธิ์ที่ test_flow.py ยังไม่คลุม (เงื่อนไขผิดพลาด ไม่ใช่ happy path)

    cd backend && pytest -q
"""
from fastapi.testclient import TestClient

from app.main import app
from scripts.seed import run as seed

c = TestClient(app)


def _login(email: str, password: str) -> str:
    r = c.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def test_login_wrong_password_rejected():
    seed(reset=True)
    r = c.post("/api/auth/login", json={"email": "staff@vris.local", "password": "wrong-password"})
    assert r.status_code == 401


def test_login_unknown_email_rejected():
    seed(reset=True)
    r = c.post("/api/auth/login", json={"email": "nobody@vris.local", "password": "x"})
    assert r.status_code == 401


def test_protected_route_requires_token():
    seed(reset=True)
    assert c.get("/api/staff/jobs").status_code == 401


def test_protected_route_rejects_invalid_token():
    seed(reset=True)
    r = c.get("/api/staff/jobs", headers={"Authorization": "Bearer not-a-real-token"})
    assert r.status_code == 401


def test_staff_cannot_access_admin_only_route():
    seed(reset=True)
    tok = _login("staff@vris.local", "staff1234")
    r = c.post("/api/vehicles", headers={"Authorization": f"Bearer {tok}"},
               json={"brand": "Toyota", "model": "Vios", "license_plate": "กก-1234", "year": 2024})
    assert r.status_code == 403


def test_admin_can_access_admin_only_route():
    seed(reset=True)
    tok = _login("admin@vris.local", "admin1234")
    r = c.post("/api/vehicles", headers={"Authorization": f"Bearer {tok}"},
               json={"brand": "Toyota", "model": "Vios", "license_plate": "กก-9999", "year": 2024})
    assert r.status_code == 200, r.text
