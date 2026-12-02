"""ตั้งค่า environment ให้ปลอดภัยสำหรับทดสอบ ก่อนไฟล์ทดสอบใดๆ import app.main

ต้องตั้งก่อน import เพราะ app.config.settings ถูกสร้างครั้งเดียวตอน import (module-level
singleton) — ไฟล์นี้ชื่อ conftest.py จึงถูก pytest โหลดก่อนไฟล์ทดสอบอื่นในโฟลเดอร์นี้เสมอ
ป้องกันไม่ให้ทดสอบไปเขียนทับ backend/vris.db จริงหรือโหลดโมเดล YOLO จริงโดยไม่ตั้งใจ
(เดิม test_flow.py ตั้งค่าแบบนี้เองที่ด้านบนไฟล์ แต่ใช้ได้ผลเฉพาะตอนมันถูก import เป็นไฟล์แรก)
"""
import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["STORAGE_DIR"] = f"{_tmp}/storage"
os.environ["MODEL_PATH"] = f"{_tmp}/none.pt"  # ไม่มีไฟล์จริง -> บังคับใช้ demo detector
os.environ["FRAMING_CHECK"] = "0"
