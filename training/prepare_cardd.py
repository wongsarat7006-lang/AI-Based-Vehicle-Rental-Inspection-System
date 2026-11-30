"""แปลง CarDD (COCO format) -> YOLO format 5 คลาสตามขอบเขตโครงงาน (ตัด tire flat ออก)

ดาวน์โหลด CarDD: https://cardd-ustc.github.io  (กรอกแบบฟอร์มขอ dataset)
หรือ mirror บน Hugging Face: https://huggingface.co/datasets/mouen5/CarDD

โครงสร้างที่คาดหวัง (CarDD_release/CarDD_COCO):
    annotations/instances_train2017.json, instances_val2017.json, instances_test2017.json
    train2017/ val2017/ test2017/

ใช้งาน:
    python prepare_cardd.py --src path/to/CarDD_COCO --dst datasets/cardd5 [--seg]
"""
from __future__ import annotations

import argparse
import json
import shutil
from collections import Counter, defaultdict
from pathlib import Path

CLASSES = ["scratch", "dent", "crack", "glass_shatter", "lamp_broken"]
MAP = {"scratch": 0, "dent": 1, "crack": 2, "glass shatter": 3, "glass_shatter": 3,
       "lamp broken": 4, "lamp_broken": 4}  # tire flat -> ตัดทิ้ง


def convert(src: Path, dst: Path, split: str, seg: bool) -> Counter:
    ann = json.loads((src / "annotations" / f"instances_{split}2017.json").read_text())
    cats = {c["id"]: MAP.get(c["name"].lower()) for c in ann["categories"]}
    imgs = {i["id"]: i for i in ann["images"]}
    by_img = defaultdict(list)
    for a in ann["annotations"]:
        by_img[a["image_id"]].append(a)
    out_split = "val" if split == "val" else split
    (dst / "images" / out_split).mkdir(parents=True, exist_ok=True)
    (dst / "labels" / out_split).mkdir(parents=True, exist_ok=True)
    cnt = Counter()
    for iid, info in imgs.items():
        W, H = info["width"], info["height"]
        lines = []
        for a in by_img.get(iid, []):
            k = cats.get(a["category_id"])
            if k is None:
                continue
            if seg and a.get("segmentation") and isinstance(a["segmentation"], list):
                poly = max(a["segmentation"], key=len)
                pts = " ".join(f"{poly[i] / W:.6f} {poly[i + 1] / H:.6f}" for i in range(0, len(poly) - 1, 2))
                lines.append(f"{k} {pts}")
            else:
                x, y, w, h = a["bbox"]
                lines.append(f"{k} {(x + w / 2) / W:.6f} {(y + h / 2) / H:.6f} {w / W:.6f} {h / H:.6f}")
            cnt[CLASSES[k]] += 1
        if not lines:  # ภาพที่มีแต่ tire flat -> ไม่ใช้ (กันเป็น background ที่ผิด)
            if by_img.get(iid):
                continue
        shutil.copy(src / f"{split}2017" / info["file_name"], dst / "images" / out_split / info["file_name"])
        (dst / "labels" / out_split / (Path(info["file_name"]).stem + ".txt")).write_text("\n".join(lines))
        cnt["_images"] += 1
    return cnt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, type=Path)
    ap.add_argument("--dst", default=Path("datasets/cardd5"), type=Path)
    ap.add_argument("--seg", action="store_true", help="สร้าง label แบบ polygon สำหรับ YOLOv8-seg")
    a = ap.parse_args()
    for sp in ("train", "val", "test"):
        if (a.src / "annotations" / f"instances_{sp}2017.json").exists():
            print(sp, dict(convert(a.src, a.dst, sp, a.seg)))
    yaml = (f"path: {a.dst.resolve()}\ntrain: images/train\nval: images/val\ntest: images/test\n"
            f"names:\n" + "".join(f"  {i}: {n}\n" for i, n in enumerate(CLASSES)))
    (a.dst / "data.yaml").write_text(yaml)
    print("สร้าง", a.dst / "data.yaml")


if __name__ == "__main__":
    main()
