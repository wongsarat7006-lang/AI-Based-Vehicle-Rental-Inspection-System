# เทรนบน Google Colab (ฟรี GPU)

> เครื่อง local RAM เหลือน้อย (~2GB) ทำให้เทรนค้าง/โดน OOM กลางทาง ใช้ Colab (GPU T4/L4 ฟรี) แทนจะเร็วและนิ่งกว่า
> ไม่ต้องอัปโหลด dataset — สคริปต์ดึงจาก HuggingFace ตรงบน Colab เลย (เน็ต Colab เร็วกว่าอัปจากบ้านมาก)

ไฟล์ที่ต้องใช้จากโปรเจกต์นี้ (ไฟล์เล็ก อัปโหลดเองได้): `training/prepare_cardd_hf.py`, `training/train.py`

---

## 1. เปิด Colab และตั้ง GPU

1. ไปที่ https://colab.research.google.com/ → New notebook
2. เมนู **Runtime → Change runtime type** → Hardware accelerator เลือก **GPU** (T4 พอ, ถ้ามี L4/A100 ให้เลือกได้ยิ่งดี) → Save

## 2. (แนะนำ) Mount Google Drive ไว้เก็บผลเทรน

กัน Colab หลุด session แล้วผลที่เทรนมาหายหมด (free tier หลุดได้ถ้าปิดแท็บ/ไม่มีการโต้ตอบนาน หรือครบ ~12 ชม.)

```python
from google.colab import drive
drive.mount('/content/drive')

import os
os.makedirs('/content/drive/MyDrive/vris_training', exist_ok=True)
```

## 3. อัปโหลดสคริปต์ 2 ไฟล์

คลิกไอคอนรูปโฟลเดอร์ (Files) ทางซ้ายของ Colab → ปุ่ม Upload → เลือกจากเครื่อง:
- `training/prepare_cardd_hf.py`
- `training/train.py`

(อัปโหลดแล้วจะไปอยู่ที่ `/content/` ซึ่งเป็นที่ cell ด้านล่างรันอยู่พอดี)

## 4. ติดตั้งไลบรารีที่ต้องใช้

```python
!pip install -q ultralytics huggingface_hub
```

*(Colab มี torch + CUDA ติดมาให้พร้อมอยู่แล้ว ไม่ต้องติดตั้งเอง)*

## 5. สร้าง dataset (ดึงจาก HuggingFace ตรง ใช้เวลาประมาณ 5-15 นาที)

```python
!python prepare_cardd_hf.py --dst datasets/cardd5
```

เช็คว่าได้ครบ (ควรได้ train ~2116 / val ~265 / test ~263 ภาพ):

```python
!find datasets/cardd5 -name "*.jpg" | wc -l
```

## 6. เทรน

```python
!python train.py --data datasets/cardd5/data.yaml --weights yolov8s.pt --epochs 120 \
    --project /content/drive/MyDrive/vris_training
```

- ใช้เวลาประมาณ 1–2 ชม. บน T4 สำหรับ 120 epochs (เร็วกว่านี้ถ้าได้ L4/A100)
- ผลเทรนจะถูกเขียนลง Google Drive ตลอด (ที่ `/content/drive/MyDrive/vris_training/vris_damage/weights/`) ต่อให้ Colab หลุด ก็ยังเก็บไว้ที่ Drive
- ถ้า Colab หลุดกลางทาง ให้เปิด notebook ใหม่ ทำซ้ำ step 1-4 แล้วรันต่อด้วย (ไม่ต้องสร้าง dataset ใหม่ถ้า mount Drive ไว้ที่เดียวกับที่เซฟ dataset แต่ถ้าไม่ได้เซฟ dataset ไว้บน Drive ก็ต้องรัน step 5 ใหม่ — ใช้เวลาไม่นาน):

```python
!python train.py --data datasets/cardd5/data.yaml \
    --weights /content/drive/MyDrive/vris_training/vris_damage/weights/last.pt \
    --epochs 120 --resume --project /content/drive/MyDrive/vris_training
```

## 7. ดาวน์โหลดผลกลับเครื่อง local

จาก Colab Files sidebar: ไปที่ `/content/drive/MyDrive/vris_training/vris_damage/weights/best.pt` → คลิกขวา → Download
(หรือถ้าไม่ได้ mount Drive ก็ไปที่ `/content/runs/detect/vris_damage/weights/best.pt`)

เซฟไฟล์ที่ดาวน์โหลดมาไว้ที่เครื่อง local:
- `training/runs/detect/<ชื่อรัน>/weights/best.pt` (ไว้เทียบผล/ดู log)
- คัดลอกไปที่ `backend/models/best.pt` เพื่อให้แอประบบใช้โมเดลตัวนี้

## 8. ประเมินผลบนเครื่อง local (ไม่ต้องมี GPU ก็รันได้ แค่ช้ากว่า)

```bash
cd training
.\..\backend\.venv\Scripts\activate
python evaluate.py --weights ../backend/models/best.pt --data ../datasets/cardd5/data.yaml --out eval_results.csv
```

เอาผลลัพธ์ที่ได้ไปกรอกใน `training/RESULTS_LOG.md` ต่อ
