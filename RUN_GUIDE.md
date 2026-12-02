# คู่มือการรันระบบ VRIS (ทุกครั้งที่เปิดเครื่อง)

> รหัสผ่านทุกบัญชีอยู่ในไฟล์ **`ACCOUNTS.private.md`** (โฟลเดอร์เดียวกับไฟล์นี้ — ไม่ขึ้น git)

---

## A. เปิดให้ผู้ทดสอบเข้าใช้ผ่านอินเทอร์เน็ต (ใช้บ่อยที่สุด)

1. เปิดเครื่อง → ต่ออินเทอร์เน็ต → **ปิดโหมดพักเครื่อง** (Settings → System → Power → Sleep = Never)
2. ดับเบิลคลิก **`start_test.bat`** ในโฟลเดอร์โปรเจค
3. รอจนขึ้นกรอบสีเขียว "ระบบพร้อมให้ทดสอบแล้ว" (ครั้งแรกหลังแก้โค้ดใช้ 1–2 นาที, ปกติไม่ถึง 30 วินาที)
4. ลิงก์ `https://xxxx.trycloudflare.com` ถูกคัดลอกไว้ในคลิปบอร์ดแล้ว → ส่งให้ผู้ทดสอบพร้อมบัญชีของแต่ละคน
5. **ห้ามปิดหน้าต่างนั้น** ระหว่างทดสอบ — เสร็จแล้วกด Enter ในหน้าต่างเพื่อปิดระบบ

**ทุกครั้งที่รันใหม่ ลิงก์จะเปลี่ยน** → ส่งลิงก์ใหม่ให้ผู้ทดสอบ (ผู้ใช้แอป Android ต้องใส่ลิงก์ใหม่ที่ "เซิร์ฟเวอร์" ในหน้าเข้าสู่ระบบ)

### ผู้ทดสอบแต่ละกลุ่มใช้อย่างไร
| กลุ่ม | วิธีเข้า |
|---|---|
| พนักงานตรวจรถ (เว็บ, iPhone/Android) | เปิดลิงก์ → เข้าสู่ระบบด้วย `testerXX@vris.local` |
| พนักงานตรวจรถ (แอป Android) | ติดตั้ง `dist\VRIS-staff.apk` → หน้าเข้าสู่ระบบ → "เซิร์ฟเวอร์" → วางลิงก์ → "ทดสอบการเชื่อมต่อ" → เข้าสู่ระบบ |
| ผู้ดูแลระบบ | เปิดลิงก์บนคอม/แท็บเล็ต → เข้าสู่ระบบด้วย `testadminXX@vris.local` |
| ลูกค้า | ไม่ต้องมีบัญชี — สแกน QR ที่หน้าจอพนักงานตอนส่งมอบ/คืนรถ |

---

## B. ใช้งาน/พัฒนาในเครื่องตัวเอง (ไม่เปิดให้คนอื่นเข้า)

ดับเบิลคลิก 2 ไฟล์ตามลำดับ (เปิดค้างไว้ทั้งสองหน้าต่าง):
1. **`start_backend.bat`** → รอขึ้น `Uvicorn running on http://0.0.0.0:8000`
2. **`start_web.bat`** → รอขึ้น `Ready`
3. เปิด http://localhost:3000 · เอกสาร API: http://localhost:8000/docs

แก้โค้ดแล้วหน้าเว็บ/backend รีโหลดเองอัตโนมัติ · ปิด: กด `Ctrl+C` ในแต่ละหน้าต่าง
มือถือใน Wi-Fi เดียวกันเข้าได้ที่ `http://<IP คอม>:3000` (ดู IP ด้วยคำสั่ง `ipconfig`) — แต่กล้องบนเว็บจะใช้ไม่ได้เพราะไม่ใช่ HTTPS ให้ใช้แบบ A

> ห้ามเปิดแบบ A และ B พร้อมกัน (ใช้พอร์ต 8000/3000 ชนกัน)

---

## คำสั่งที่ใช้บ่อย (PowerShell ในโฟลเดอร์โปรเจค)

```powershell
# --- ถ้าไม่อยากใช้ .bat: รัน backend และเว็บเอง (2 หน้าต่าง) ---
cd backend; .\.venv\Scripts\activate; uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
cd web; npm run dev

# --- บัญชีผู้ใช้ ---
cd backend; .\.venv\Scripts\python scripts\setup_accounts.py            # สุ่มรหัสใหม่ + สร้างบัญชีผู้ทดสอบ (เขียนทับ ACCOUNTS.private.md)
cd backend; .\.venv\Scripts\python scripts\setup_accounts.py --staff 10 # ผู้ทดสอบฝั่งพนักงาน 10 คน
#   หรือเพิ่ม/ปิดบัญชี/ตั้งรหัสใหม่ทีละคนที่หน้าเว็บ "ผู้ใช้งาน" (เข้าด้วยบัญชีผู้ดูแลระบบ)

# --- ทดสอบโค้ด ---
cd backend; .\.venv\Scripts\python -m pytest -q
cd web; npx tsc --noEmit; npm run build

# --- แอป Android (สร้าง APK ใหม่หลังแก้โค้ดแอป) ---
cd mobile; flutter build apk --release
Copy-Item build\app\outputs\flutter-apk\app-release.apk ..\dist\VRIS-staff.apk

# --- ผลการทดลองบทที่ 4 (จดลง training\RESULTS_LOG.md) ---
cd training; ..\backend\.venv\Scripts\python evaluate.py --weights ..\backend\models\best.pt --data datasets\cardd5\data.yaml
cd backend; .\.venv\Scripts\python ..\training\evaluate_matching.py --pairs ..\training\pairs
```

---

## สำรอง / กู้คืนข้อมูล

ข้อมูลทั้งหมดอยู่ที่ `backend\vris.db` (ฐานข้อมูล) และ `backend\storage\` (ภาพและรายงาน) — ปิดระบบก่อนสำรอง

```powershell
# สำรอง
Copy-Item backend\vris.db "backend\vris.db.bak-$(Get-Date -Format yyyyMMdd-HHmm)"
Compress-Archive backend\storage "backup-storage-$(Get-Date -Format yyyyMMdd-HHmm).zip"
# กู้คืน: ปิดระบบ แล้วคัดลอกไฟล์ .bak-... กลับมาเป็น backend\vris.db
```

**ห้ามรัน `python scripts\seed.py --reset`** กับข้อมูลจริง — จะลบข้อมูลทั้งหมดและรหัสผ่านกลับเป็นค่าเริ่มต้น

---

## แก้ปัญหา

| อาการ | วิธีแก้ |
|---|---|
| `พอร์ต 8000/3000 ถูกใช้งานอยู่` | ปิดหน้าต่าง start_backend/start_web/start_test ที่เปิดค้าง หรือรีสตาร์ทเครื่อง |
| `ยังใช้รหัสผ่านเริ่มต้นอยู่` | รัน `setup_accounts.py` (ดูด้านบน) แล้วเปิด start_test.bat ใหม่ |
| ผู้ทดสอบเปิดลิงก์ไม่ขึ้น | ตรวจว่าหน้าต่าง start_test ยังเปิดอยู่และคอมต่อเน็ต / ลิงก์ใหม่อาจใช้ได้หลังรอ 10–30 วินาที |
| แอป Android ขึ้น "เชื่อมต่อเซิร์ฟเวอร์ไม่ได้" | ใส่ลิงก์ล่าสุดที่ "เซิร์ฟเวอร์" ในหน้าเข้าสู่ระบบ |
| กล้องบนเว็บไม่เปิด | ต้องเปิดผ่านลิงก์ https (แบบ A) และกดอนุญาตกล้องในเบราว์เซอร์ / ใช้ปุ่ม "เลือกไฟล์" แทนได้ |
| Dashboard ขึ้นป้าย DEMO | ไม่มี `backend\models\best.pt` → รัน `cd backend; .\.venv\Scripts\python scripts\download_model.py` |
| ดู error ของ backend | ปิด start_test แล้วเปิด `start_backend.bat` — ข้อความ error จะแสดงในหน้าต่างนั้น |
