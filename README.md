# ระบบตรวจสภาพรถเช่าด้วยปัญญาประดิษฐ์ (AI-Based Vehicle Rental Inspection System)

โค้ดของระบบตามภาคนิพนธ์ (บทที่ 1–3) และข้อเสนอแนะของกรรมการ: **Image Alignment + YOLOv8 Detection + IoU Matching**
ใช้เปรียบเทียบภาพก่อนเช่าและหลังคืนรถ แยกรอยเดิมออกจากรอยใหม่ วัดขนาดรอย จัดระดับความรุนแรง ประเมินราคา
แล้วคำนวณยอดที่ผู้เช่าต้องรับผิดชอบตามความคุ้มครอง (หลัก MIN กับค่า Excess)

```
├── backend/     FastAPI + AI pipeline (OpenCV, YOLOv8) + รายงาน PDF ภาษาไทย
├── web/         Next.js + Tailwind: Dashboard ผู้ดูแล, หน้างานพนักงาน, หน้าลูกค้า (ลิงก์ ไม่ต้องมีบัญชี)
├── mobile/      Flutter: แอปพนักงานถ่ายภาพ 8 จุด + Ghost Overlay + ถ่ายอัตโนมัติเมื่อมือนิ่ง
├── training/    สคริปต์แปลง CarDD เป็น 5 คลาส, เทรน, ประเมิน mAP และประเมินการจับคู่ก่อน-หลัง
└── database/    schema.sql สำหรับ PostgreSQL / Supabase (14 ตารางตามพจนานุกรมข้อมูล)
```

## เริ่มใช้งานเร็ว (Windows)

ต้องมี **Python 3.10+** และ **Node.js 20+**

```bat
:: 1) Backend
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python scripts\download_model.py      :: ดาวน์โหลดโมเดล YOLOv8 ที่เทรนบน CarDD แล้ว
python scripts\seed.py                :: ผู้ใช้ทดลอง + ราคาอ้างอิง + ความคุ้มครอง + รถตัวอย่าง
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

:: 2) Web (เปิดอีกหน้าต่าง)
cd web
copy env.local.example .env.local
npm install
npm run dev
```

เปิด http://localhost:3000 · API docs: http://localhost:8000/docs

หรือดับเบิลคลิก `start_backend.bat` แล้วตามด้วย `start_web.bat` — **ขั้นตอนทุกครั้งที่เปิดเครื่องดูใน [RUN_GUIDE.md](RUN_GUIDE.md)**

บัญชีเริ่มต้นหลัง seed (`admin@vris.local / admin1234`, `staff@vris.local / staff1234`) ใช้ได้เฉพาะตอนพัฒนาในเครื่อง
ก่อนเปิดให้คนอื่นใช้ให้รัน `python scripts/setup_accounts.py` (ใน `backend/`) — สุ่มรหัสใหม่ + สร้างบัญชีผู้ทดสอบ
แล้วบันทึกไว้ที่ `ACCOUNTS.private.md` (ไม่ขึ้น git)

> ถ้ายังไม่มี `backend/models/best.pt` ระบบจะทำงานในโหมด **DEMO** (ตัวตรวจจับแบบ Image Processing ธรรมดา)
> เพื่อให้ลองครบทุกขั้นตอนได้ก่อน — Dashboard จะแสดงป้าย DEMO ไว้ ห้ามใช้ผลโหมดนี้ในบทที่ 4

## เปิดให้ผู้ใช้ทดสอบผ่านอินเทอร์เน็ต (HTTPS)

ดับเบิลคลิก **`start_test.bat`** (ต้องรัน `start_backend.bat` สำเร็จมาก่อนอย่างน้อยหนึ่งครั้ง)
สคริปต์จะเปิด backend (AI) → build/เปิดหน้าเว็บ → เปิดลิงก์ `https://xxxx.trycloudflare.com` ด้วย Cloudflare Quick Tunnel (ฟรี ไม่ต้องสมัคร)
แล้วแสดงลิงก์และคัดลอกไว้ในคลิปบอร์ด — กด Enter ในหน้าต่างนั้นเพื่อปิดระบบ

| ผู้ทดสอบ | ใช้อะไร |
|---|---|
| ผู้ดูแลระบบ / พนักงาน (iPhone หรือ Android) | เปิดลิงก์ในเบราว์เซอร์ → เข้าสู่ระบบ (กล้องบนเว็บใช้ได้เพราะเป็น HTTPS) |
| พนักงานที่ใช้แอป Android | ติดตั้ง `dist/VRIS-staff.apk` → หน้าเข้าสู่ระบบ → "เซิร์ฟเวอร์" → ใส่ลิงก์เดียวกัน → ทดสอบการเชื่อมต่อ |
| ลูกค้า | สแกน QR จากหน้าจอพนักงาน (ไม่ต้องมีบัญชี) |

- เว็บ Next.js ส่งต่อ `/api` และ `/files` ไปที่ backend ให้ ทั้งระบบจึงใช้ลิงก์เดียว (backend ฟังเฉพาะ 127.0.0.1)
- ลิงก์เปลี่ยนทุกครั้งที่รันใหม่ และคอมต้องเปิด/ต่อเน็ตไว้ตลอดช่วงทดสอบ (ปิดโหมดพักเครื่อง)
- **ก่อนแจกลิงก์**: เปลี่ยนรหัสผ่านบัญชีทดลองที่หน้า "ผู้ใช้งาน" และสร้างบัญชีให้ผู้ทดสอบแต่ละคน เพราะใครมีลิงก์ก็เข้าหน้าเข้าสู่ระบบได้
- จดผลการทดสอบใน `training/RESULTS_LOG.md` (หัวข้อ 3 ภาคสนาม, หัวข้อ 5 ความพึงพอใจ)

## โมเดล AI และ Dataset

| ตัวเลือก | รายละเอียด |
|---|---|
| **โมเดลสำเร็จรูป (แนะนำเริ่มต้น)** | `abdullahg7/cardd-yolov8s` บน Hugging Face: YOLOv8s ที่ fine-tune บน CarDD (v2.0 เป็นแบบ segmentation, v1.0 เป็น detection) คลาสตรงกับโครงงานทุกตัว + tire_flat ซึ่งระบบตัดทิ้งอัตโนมัติ — `python scripts/download_model.py` |
| **Dataset หลัก** | **CarDD** (USTC, IEEE T-ITS 2023): 4,000 ภาพความละเอียดสูง, 9,000+ instances, 6 คลาส (dent, scratch, crack, glass shatter, lamp broken, tire flat) — https://cardd-ustc.github.io (กรอกฟอร์มขอ) หรือ mirror `mouen5/CarDD` บน Hugging Face |
| **เทรนเอง / fine-tune ต่อ** | `training/prepare_cardd.py` → `training/train.py` (แนะนำ Google Colab GPU) แล้วคัดลอก `best.pt` ไปที่ `backend/models/` |

ระบบอ่านชื่อคลาสจากโมเดลและแมปเป็น 5 ประเภทให้เอง (`app/ai/detector.py`) จึงใช้โมเดลจากแหล่งอื่นที่ตั้งชื่อคลาสต่างกันได้
ควร fine-tune เพิ่มด้วยภาพรถจากร้านเช่าจริงที่ถ่ายตาม 8 มุมมาตรฐาน เพราะ CarDD เป็นภาพระยะใกล้จากงานประกัน

### ตัวชี้วัดสำหรับบทที่ 4
- `training/evaluate.py` → Precision / Recall / mAP50 / mAP50-95 รายคลาส (CSV)
- `training/evaluate_matching.py` → Precision/Recall ของ “ความเสียหายใหม่” แบบ end-to-end (Alignment + Detection + Matching) จากคู่ภาพจริงที่ติดป้ายเอง
- Dashboard → อัตราที่พนักงานต้องแก้ไขผล AI (correction rate), ค่าความมั่นใจเฉลี่ย

## ขั้นตอนการทำงาน (ตรง Use Case บทที่ 3)

1. **Admin** สร้างรถ / สัญญาเช่า (หรือใช้ข้อมูล seed) และตั้งราคาอ้างอิง 5 ประเภท × 3 ระดับ + แพ็กเกจความคุ้มครอง
2. **พนักงาน – ก่อนเช่า**: ถ่าย 8 มุม → ระบบตรวจคุณภาพภาพ (เบลอ/มืด) + ตรวจจับรอยเดิมเป็น baseline ทันที → พนักงานปฏิเสธผลที่ผิดได้ → บันทึกเลขไมล์/น้ำมัน → ยืนยัน
3. **ลูกค้า (มือถือ, สแกน QR)**: ดูภาพรถทุกมุม → **เลือกซื้อ/ไม่ซื้อความคุ้มครอง** (ข้อเสนอแนะกรรมการ) → เซ็นรับรถ → ได้ PDF
4. **พนักงาน – คืนรถ**: ถ่าย 8 มุม (มี Ghost Overlay ภาพก่อนเช่า) → กด “ประมวลผล” →
   ORB + RANSAC Homography (สำรองด้วย ECC) จัดภาพให้ตรงกัน → YOLOv8 ตรวจจับ → IoU / ระยะจุดศูนย์กลาง จับคู่กับรอยเดิม →
   รอยที่ไม่มีคู่ หรือรอยเดิมที่ขยายใหญ่ขึ้นเกิน 2 เท่า = **ความเสียหายใหม่** → วัดขนาด (มม.) → จัดระดับ → ประเมินราคา
5. **พนักงานตรวจทาน**: เปลี่ยนสถานะใหม่/เดิม, ปรับระดับ, ปรับราคา, ยกเว้นไม่คิดเงิน → ยืนยัน
6. **ลูกค้า**: ดูภาพเปรียบเทียบก่อน–หลัง รายละเอียดรอยใหม่ ขั้นตอนคำนวณ MIN(ค่าเสียหาย, Excess) → เซ็นคืนรถ → ปิดงาน + เก็บ PDF

## ส่วนที่ขยายจากเอกสาร
- เพิ่มคอลัมน์ใน `rentals` (coverage_id, access_token, เลขไมล์/น้ำมัน), `damage_references.severity` (ราคาแยกตามระดับตามภาพ 3.24),
  `damage_detections.width_mm/height_mm/source/is_rejected`, `inspection_reports.report_type` (pickup/return) — ดู `# ext` ใน `backend/app/models.py`
- การแปลงพิกเซลเป็นมิลลิเมตรใช้ค่า `VIEW_WIDTH_MM` (ความกว้างของตัวรถที่ภาพครอบคลุมเมื่อถ่ายตามระยะมาตรฐาน) — ควรสอบเทียบจากการวัดจริงแล้วอธิบายเป็นข้อจำกัดในบทที่ 5

## ใช้ Supabase แทน SQLite
1. สร้างโปรเจกต์ Supabase → SQL Editor → รัน `database/schema.sql` (หรือปล่อยให้ backend สร้างตารางเอง)
2. ตั้งค่าใน `backend/.env`: `DATABASE_URL=postgresql+psycopg://...`, `STORAGE_BACKEND=supabase`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`
3. `python scripts/seed.py`

## ทดสอบ
```bash
cd backend && pytest -q      # unit + flow ทั้งระบบ (รับรถ → ลูกค้าเลือกประกัน/เซ็น → คืนรถ → AI เปรียบเทียบ → ยืนยัน → เซ็นคืน)
```
