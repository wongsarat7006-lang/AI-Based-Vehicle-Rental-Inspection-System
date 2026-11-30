"""ดาวน์โหลดโมเดล YOLOv8 ที่เทรนบน CarDD แล้ว (มีคนเผยแพร่บน Hugging Face)

    pip install huggingface_hub ultralytics
    python scripts/download_model.py            # v2.0 (YOLOv8s-seg, แนะนำ: มี mask วัดขนาดรอยได้ดีกว่า)
    python scripts/download_model.py --v1       # v1.0 (YOLOv8s detect)

ที่มา: https://huggingface.co/abdullahg7/cardd-yolov8s  (CarDD 6 คลาส; ระบบตัด tire_flat ทิ้งอัตโนมัติ)
ถ้าดาวน์โหลดไม่ได้ ให้เทรนเองด้วยโฟลเดอร์ training/ แล้ววางไฟล์ best.pt ที่ backend/models/best.pt
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

DEST = Path(__file__).resolve().parent.parent / "models" / "best.pt"
REPO = "abdullahg7/cardd-yolov8s"


def main():
    from huggingface_hub import hf_hub_download

    fname = "v1.0/best.pt" if "--v1" in sys.argv else "v2.0/best.pt"
    print(f"กำลังดาวน์โหลด {REPO}/{fname} ...")
    p = hf_hub_download(repo_id=REPO, filename=fname)
    DEST.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(p, DEST)
    print(f"บันทึกที่ {DEST}")
    try:
        from ultralytics import YOLO

        mdl = YOLO(str(DEST))
        print("task:", mdl.task, "classes:", mdl.names)
    except Exception as e:  # pragma: no cover
        print("โหลดทดสอบไม่สำเร็จ:", e)
    try:  # โมเดล COCO สำหรับตรวจว่าภาพถ่ายตรงมุม (ตัวรถอยู่ในกรอบ)
        from ultralytics import YOLO

        YOLO("yolov8n.pt")
        print("ดาวน์โหลด yolov8n.pt (ตรวจมุมภาพ) สำเร็จ")
    except Exception as e:  # pragma: no cover
        print("ดาวน์โหลด yolov8n.pt ไม่สำเร็จ (ระบบจะข้ามการตรวจมุมภาพ):", e)


if __name__ == "__main__":
    main()
