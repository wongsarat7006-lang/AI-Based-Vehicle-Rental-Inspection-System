"""ประเมินขั้นตอนเปรียบเทียบก่อน-หลัง (Alignment + IoU Matching) แบบ end-to-end

เตรียมโฟลเดอร์ทดสอบ:
    pairs/<case>/pre.jpg, pairs/<case>/post.jpg, pairs/<case>/truth.json
truth.json = {"new": [[x, y, w, h], ...]}  # กรอบความเสียหายใหม่ในพิกัดภาพ pre (ติดป้ายด้วยมือ)

    cd backend && python ../training/evaluate_matching.py --pairs ../training/pairs
ให้ผล Precision/Recall ของ "ความเสียหายใหม่" ซึ่งเป็นตัวชี้วัดหลักของระบบ
"""
import argparse
import json
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path.cwd()))
from app.ai.alignment import align  # noqa: E402
from app.ai.detector import get_detector  # noqa: E402
from app.ai.matching import iou, match  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", required=True, type=Path)
    ap.add_argument("--iou", type=float, default=0.3)
    a = ap.parse_args()
    det = get_detector()
    tp = fp = fn = 0
    for case in sorted(p for p in a.pairs.iterdir() if p.is_dir()):
        pre, post = cv2.imread(str(case / "pre.jpg")), cv2.imread(str(case / "post.jpg"))
        truth = json.loads((case / "truth.json").read_text())["new"]
        ar = align(pre, post)
        d_pre, d_post = det.detect(pre), det.detect(ar.aligned)
        res = match(d_pre, d_post, pre.shape[1], pre.shape[0])
        pred = [d_post[r.post_index] for r in res if r.is_new]
        used = set()
        for p in pred:
            hit = next((i for i, t in enumerate(truth) if i not in used and
                        iou(p.xyxy, (t[0], t[1], t[0] + t[2], t[1] + t[3])) >= a.iou), None)
            if hit is None:
                fp += 1
            else:
                used.add(hit)
                tp += 1
        fn += len(truth) - len(used)
        print(f"{case.name}: align={ar.method}({ar.score}) pred_new={len(pred)} truth={len(truth)}")
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    print(f"TP={tp} FP={fp} FN={fn}  Precision={prec:.3f} Recall={rec:.3f} F1={2 * prec * rec / max(1e-9, prec + rec):.3f}")


if __name__ == "__main__":
    main()
