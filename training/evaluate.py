"""ประเมินโมเดลบนชุดทดสอบ: Precision / Recall / mAP50 / mAP50-95 แยกรายคลาส (ใช้ในบทที่ 4)

    python evaluate.py --weights ../backend/models/best.pt --data datasets/cardd5/data.yaml
"""
import argparse
import csv

from ultralytics import YOLO

KEEP = {"scratch", "dent", "crack", "glass_shatter", "glass shatter", "lamp_broken", "lamp broken"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--split", default="test")
    ap.add_argument("--out", default="eval_results.csv")
    a = ap.parse_args()
    model = YOLO(a.weights)
    m = model.val(data=a.data, split=a.split, plots=True)
    rows = []
    for i, name in model.names.items():
        if name.lower() not in KEEP:
            continue
        p, r, ap50, ap = m.box.class_result(list(m.box.ap_class_index).index(i)) if i in m.box.ap_class_index else (0, 0, 0, 0)
        rows.append({"class": name, "precision": round(p, 4), "recall": round(r, 4), "mAP50": round(ap50, 4), "mAP50-95": round(ap, 4)})
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
    print("บันทึก", a.out)


if __name__ == "__main__":
    main()
