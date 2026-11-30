"""เทรน YOLOv8 สำหรับตรวจจับความเสียหาย 5 ประเภท

    pip install ultralytics
    # เริ่มจากโมเดลที่เทรนบน CarDD แล้ว (fine-tune ต่อด้วยภาพรถเช่าจริงของร้าน) — แนะนำ
    python train.py --data datasets/cardd5/data.yaml --weights ../backend/models/best.pt --epochs 50
    # หรือเริ่มจาก COCO pretrained
    python train.py --data datasets/cardd5/data.yaml --weights yolov8s.pt --epochs 120

แนะนำให้รันบน Google Colab (GPU T4) — ใช้เวลาประมาณ 1–2 ชม. สำหรับ 120 epochs
ผลลัพธ์: runs/detect/<name>/weights/best.pt -> คัดลอกไปที่ backend/models/best.pt
"""
import argparse

from ultralytics import YOLO


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--weights", default="yolov8s.pt")
    ap.add_argument("--epochs", type=int, default=120)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--name", default="vris_damage")
    a = ap.parse_args()

    model = YOLO(a.weights)
    model.train(data=a.data, epochs=a.epochs, imgsz=a.imgsz, batch=a.batch, name=a.name,
                patience=30, cos_lr=True, close_mosaic=10,
                # augmentation ที่เหมาะกับภาพถ่ายรถหน้างาน (แสงต่างกัน มุมต่างเล็กน้อย)
                hsv_h=0.015, hsv_s=0.6, hsv_v=0.4, degrees=5, translate=0.1, scale=0.4, fliplr=0.5, mosaic=1.0)
    metrics = model.val(data=a.data, split="test")
    print("mAP50:", metrics.box.map50, "mAP50-95:", metrics.box.map)


if __name__ == "__main__":
    main()
