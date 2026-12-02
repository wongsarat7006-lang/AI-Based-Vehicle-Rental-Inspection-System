"""ตั้งรหัสผ่านใหม่ให้บัญชีทดลอง + สร้างบัญชีผู้ทดสอบ แล้วบันทึกรหัสลงไฟล์ ACCOUNTS.private.md (ไม่ขึ้น git)

    cd backend
    .venv\\Scripts\\python scripts\\setup_accounts.py              # ตั้งรหัสใหม่ทุกบัญชีในรายการ + สร้างบัญชีที่ยังไม่มี
    .venv\\Scripts\\python scripts\\setup_accounts.py --staff 8    # ผู้ทดสอบฝั่งพนักงาน 8 คน (ค่าเริ่มต้น 5)

ทุกครั้งที่รัน รหัสผ่านของบัญชีในรายการจะถูกสุ่มใหม่ — แจกรหัสจากไฟล์ล่าสุดเท่านั้น
บัญชีอื่นที่สร้างจากหน้า "ผู้ใช้งาน" จะไม่ถูกแตะ
"""
from __future__ import annotations

import argparse
import secrets
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select  # noqa: E402

from app import models as m  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.security import hash_password  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "ACCOUNTS.private.md"
# ไม่มีตัวที่สับสนง่าย (0/O, 1/l/I) เพื่อให้ผู้ทดสอบพิมพ์ตามได้
ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


def new_password() -> str:
    part = lambda: "".join(secrets.choice(ALPHABET) for _ in range(4))  # noqa: E731
    return f"Vris-{part()}-{part()}"


def upsert(db, email: str, name: str, role: str, employee_id: str | None) -> tuple[str, bool]:
    pw = new_password()
    u = db.scalar(select(m.User).where(m.User.email == email))
    created = u is None
    if created:
        u = m.User(name=name, email=email, role=role, password_hash=hash_password(pw))
        db.add(u)
        db.flush()
        if role == "staff":
            eid = employee_id
            if db.scalar(select(m.Staff).where(m.Staff.employee_id == eid)):
                eid = f"EMP{u.user_id:04d}"
            db.add(m.Staff(user_id=u.user_id, employee_id=eid))
        else:
            db.add(m.Admin(user_id=u.user_id))
    else:
        u.password_hash = hash_password(pw)
        u.is_active = True
    return pw, created


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--staff", type=int, default=5, help="จำนวนบัญชีผู้ทดสอบฝั่งพนักงาน")
    ap.add_argument("--admins", type=int, default=2, help="จำนวนบัญชีผู้ทดสอบฝั่งผู้ดูแลระบบ")
    a = ap.parse_args()

    Base.metadata.create_all(engine)
    plan = [("admin@vris.local", "ผู้ดูแลระบบ", "admin", None, "บัญชีหลักของเจ้าของโปรเจค — ไม่ต้องแจก"),
            ("staff@vris.local", "สมชาย ตรวจรถ", "staff", "EMP0001", "บัญชีพนักงานของเจ้าของโปรเจค — ไม่ต้องแจก")]
    plan += [(f"tester{i:02d}@vris.local", f"ผู้ทดสอบ พนักงาน {i}", "staff", f"TST{i:03d}", "แจกผู้ทดสอบฝั่งพนักงานตรวจรถ")
             for i in range(1, a.staff + 1)]
    plan += [(f"testadmin{i:02d}@vris.local", f"ผู้ทดสอบ ผู้ดูแล {i}", "admin", None, "แจกผู้ทดสอบฝั่งผู้ดูแลระบบ")
             for i in range(1, a.admins + 1)]

    rows = []
    with SessionLocal() as db:
        for email, name, role, eid, note in plan:
            pw, created = upsert(db, email, name, role, eid)
            rows.append((email, pw, "ผู้ดูแลระบบ" if role == "admin" else "พนักงานตรวจรถ", name, note, created))
        db.commit()

    lines = [
        "# บัญชีผู้ใช้ระบบ VRIS (ข้อมูลลับ — ห้ามอัปโหลดหรือส่งทั้งไฟล์)",
        "",
        f"สร้างเมื่อ {datetime.now():%d/%m/%Y %H:%M} ด้วย `backend/scripts/setup_accounts.py`",
        "ไฟล์นี้อยู่ใน `.gitignore` แล้ว — ถ้ารันสคริปต์ใหม่ รหัสในไฟล์นี้จะใช้ไม่ได้อีก (ใช้ไฟล์ล่าสุดเสมอ)",
        "",
        "| อีเมล (ใช้เข้าสู่ระบบ) | รหัสผ่าน | บทบาท | ชื่อในระบบ | หมายเหตุ |",
        "|---|---|---|---|---|",
    ]
    lines += [f"| {e} | `{p}` | {r} | {n} | {note} |" for e, p, r, n, note, _ in rows]
    lines += [
        "",
        "## เปิดระบบให้ทดสอบ (ทุกครั้งที่เปิดเครื่อง) — รายละเอียดเต็มใน RUN_GUIDE.md",
        "1. ต่ออินเทอร์เน็ต + ปิดโหมดพักเครื่อง",
        "2. ดับเบิลคลิก `start_test.bat` → รอกรอบสีเขียว → ลิงก์ https ถูกคัดลอกไว้แล้ว",
        "3. ส่งลิงก์ + บัญชีของแต่ละคนให้ผู้ทดสอบ (แอป Android: ใส่ลิงก์ที่ \"เซิร์ฟเวอร์\" ในหน้าเข้าสู่ระบบ)",
        "4. ห้ามปิดหน้าต่าง start_test ระหว่างทดสอบ — เสร็จแล้วกด Enter เพื่อปิดระบบ (ลิงก์จะเปลี่ยนทุกครั้งที่เปิดใหม่)",
        "",
        "ใช้งานเองในเครื่อง: `start_backend.bat` แล้ว `start_web.bat` → http://localhost:3000",
        "",
        "## วิธีแจกให้ผู้ทดสอบ",
        "- ส่งให้แต่ละคนเฉพาะ **ลิงก์ + อีเมล + รหัสผ่านของคนนั้น** (ไม่ส่งไฟล์นี้ทั้งไฟล์)",
        "- ลูกค้าไม่ต้องมีบัญชี — สแกน QR จากหน้าจอพนักงานได้เลย",
        "- ผู้ทดสอบทำเสร็จแล้ว: ปิดบัญชีได้ที่หน้า \"ผู้ใช้งาน\" (ข้อมูลการตรวจยังอยู่ครบ)",
        "- ต้องการบัญชีเพิ่ม: สร้างที่หน้า \"ผู้ใช้งาน\" หรือรัน `setup_accounts.py --staff <จำนวน>` (จะสุ่มรหัสใหม่ทุกบัญชีในรายการ)",
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    made = sum(1 for r in rows if r[5])
    print(f"ตั้งรหัสใหม่ {len(rows) - made} บัญชี, สร้างใหม่ {made} บัญชี -> {OUT}")


if __name__ == "__main__":
    main()
