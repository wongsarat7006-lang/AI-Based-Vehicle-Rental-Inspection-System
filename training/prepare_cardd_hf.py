"""แปลง CarDD จาก HuggingFace mirror (mouen5/CarDD, fiftyone format) -> YOLO format 5 คลาส
(ตัด tire_flat ออกเหมือน prepare_cardd.py — ขอบเขตโครงงานนี้ไม่รวมยางแบน)

หมายเหตุสำคัญ: mirror นี้มีแค่ 2,816 ภาพ ซึ่งคือ "train split" เดิมของ CarDD เท่านั้น
(ของจริงมี train 2,816 + val 810 + test 374 = 4,000 ภาพ) ไม่มี field ระบุรถ/แหล่งที่มา
เพื่อ group ป้องกัน data leakage ตรงๆ จึงใช้ perceptual hash (dHash) หาภาพที่คล้ายกันมาก
(เช่น มุมเดียวกัน ถ่ายต่อเนื่องจากรถคันเดียวกัน) แล้วจัดให้อยู่ split เดียวกัน ลดโอกาสรั่วระหว่าง
train/val/test — นี่คือการประมาณ ไม่ใช่การตัดตามรถจริง เพราะ dataset ไม่มี metadata รถให้ใช้

ใช้งาน:
    pip install huggingface_hub
    python prepare_cardd_hf.py --dst datasets/cardd5 [--limit 50]  # --limit สำหรับทดสอบเร็วๆ
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

CLASSES = ["scratch", "dent", "crack", "glass_shatter", "lamp_broken"]
LABEL_MAP = {"scratch": 0, "dent": 1, "crack": 2, "glass shatter": 3, "lamp broken": 4, "tire flat": None}


def dhash(img: Image.Image, size: int = 8) -> int:
    g = np.asarray(img.convert("L").resize((size + 1, size), Image.LANCZOS), dtype=np.int16)
    diff = g[:, 1:] > g[:, :-1]
    bits = 0
    for b in diff.flatten():
        bits = (bits << 1) | int(b)
    return bits


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def cluster_by_hash(hashes: dict[str, int], thresh: int = 6) -> dict[str, int]:
    """Union-find: ภาพที่ hash ต่างกัน <= thresh bit ถือว่าเป็นกลุ่มเดียวกัน (คล้ายกันมาก)."""
    names = list(hashes.keys())
    parent = {n: n for n in names}

    def find(x: str) -> str:
        while parent[x] != x:
            x = parent[x]
        return x

    def union(x: str, y: str) -> None:
        rx, ry = find(x), find(y)
        if rx != ry:
            parent[rx] = ry

    for i, ni in enumerate(names):
        for nj in names[i + 1:]:
            if hamming(hashes[ni], hashes[nj]) <= thresh:
                union(ni, nj)
    return {n: find(n) for n in names}


def split_clusters(cluster_of: dict[str, str], ratios=(0.8, 0.1, 0.1), seed: int = 42) -> dict[str, str]:
    groups: dict[str, list[str]] = defaultdict(list)
    for name, cl in cluster_of.items():
        groups[cl].append(name)
    cluster_ids = sorted(groups.keys())
    rng = np.random.default_rng(seed)
    rng.shuffle(cluster_ids)
    n_total = sum(len(g) for g in groups.values())
    target_train, target_val = ratios[0] * n_total, ratios[1] * n_total
    split_of: dict[str, str] = {}
    n_train = n_val = 0
    for cl in cluster_ids:
        members = groups[cl]
        if n_train < target_train:
            split, n_train = "train", n_train + len(members)
        elif n_val < target_val:
            split, n_val = "val", n_val + len(members)
        else:
            split = "test"
        for m in members:
            split_of[m] = split
    return split_of


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="mouen5/CarDD")
    ap.add_argument("--dst", default=Path("datasets/cardd5"), type=Path)
    ap.add_argument("--hash-thresh", type=int, default=6, help="bit distance สูงสุดที่ถือว่าเป็นภาพคล้ายกัน (0-64)")
    ap.add_argument("--limit", type=int, default=0, help="จำกัดจำนวนภาพ สำหรับทดสอบสคริปต์เร็วๆ (0 = ทั้งหมด)")
    a = ap.parse_args()

    from huggingface_hub import hf_hub_download

    samples_path = hf_hub_download(repo_id=a.repo, filename="samples.json", repo_type="dataset")
    samples = json.loads(Path(samples_path).read_text(encoding="utf-8"))["samples"]
    if a.limit:
        samples = samples[: a.limit]
    print(f"โหลด samples.json: {len(samples)} ภาพ")

    for sp in ("train", "val", "test"):
        (a.dst / "images" / sp).mkdir(parents=True, exist_ok=True)
        (a.dst / "labels" / sp).mkdir(parents=True, exist_ok=True)

    hashes: dict[str, int] = {}
    kept: dict[str, tuple[Path, list[str]]] = {}
    for i, s in enumerate(samples):
        rel = s["filepath"]
        local_path = Path(hf_hub_download(repo_id=a.repo, filename=rel, repo_type="dataset"))
        dets = s.get("detections", {}).get("detections", [])
        W, H = s["metadata"]["width"], s["metadata"]["height"]
        lines = []
        for d in dets:
            k = LABEL_MAP.get(d["label"])
            if k is None:
                continue
            x, y, w, h = d["bounding_box"]  # top-left, normalized
            cx, cy = x + w / 2, y + h / 2
            lines.append(f"{k} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}")
        if not lines and dets:
            continue  # ภาพที่มีแต่ tire_flat -> ตัดทิ้ง กันเป็น background ที่ผิด
        with Image.open(local_path) as img:
            hashes[rel] = dhash(img)
        kept[rel] = (local_path, lines)
        if (i + 1) % 200 == 0:
            print(f"  ประมวลผลแล้ว {i + 1}/{len(samples)}")

    print(f"เก็บไว้ {len(kept)} ภาพ (ตัดภาพที่มีแต่ tire_flat ออก {len(samples) - len(kept)} ภาพ)")

    print("หา cluster ภาพคล้ายกัน (dHash, thresh=%d bit) ..." % a.hash_thresh)
    cluster_of = cluster_by_hash(hashes, a.hash_thresh)
    n_clusters = len(set(cluster_of.values()))
    print(f"พบ {n_clusters} กลุ่ม จาก {len(hashes)} ภาพ (กลุ่มที่มีมากกว่า 1 ภาพ = สงสัยว่าคล้ายกัน/รถเดียวกัน)")

    split_of = split_clusters(cluster_of)

    import shutil
    counts = defaultdict(int)
    for rel, (local_path, lines) in kept.items():
        split = split_of[rel]
        stem = Path(rel).stem
        shutil.copy(local_path, a.dst / "images" / split / f"{stem}.jpg")
        (a.dst / "labels" / split / f"{stem}.txt").write_text("\n".join(lines), encoding="utf-8")
        counts[split] += 1

    yaml = (f"path: {a.dst.resolve()}\ntrain: images/train\nval: images/val\ntest: images/test\n"
            f"names:\n" + "".join(f"  {i}: {n}\n" for i, n in enumerate(CLASSES)))
    (a.dst / "data.yaml").write_text(yaml, encoding="utf-8")
    print("จำนวนภาพต่อ split:", dict(counts))
    print("สร้าง", a.dst / "data.yaml")


if __name__ == "__main__":
    main()
