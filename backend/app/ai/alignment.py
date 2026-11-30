"""Image Alignment (OpenCV): ปรับภาพหลังคืนรถให้อยู่ในกรอบเดียวกับภาพก่อนเช่า

ขั้นตอน: ORB keypoints -> KNN match + Lowe ratio test -> RANSAC Homography
ถ้าจุดคู่ไม่พอ/Homography ผิดรูป จะลอง ECC (Euclidean) เป็นวิธีสำรอง
ผลลัพธ์มีคะแนน alignment (0–1) ใช้แจ้งพนักงานให้ถ่ายซ้ำเมื่อมุมต่างกันมาก
"""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class AlignResult:
    aligned: np.ndarray
    homography: np.ndarray
    score: float
    method: str
    inliers: int = 0


def _resize_max(img: np.ndarray, max_side: int = 1280) -> tuple[np.ndarray, float]:
    h, w = img.shape[:2]
    s = min(1.0, max_side / max(h, w))
    if s < 1.0:
        img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    return img, s


def _homography_ok(H: np.ndarray, w: int, h: int) -> bool:
    if H is None or not np.isfinite(H).all():
        return False
    corners = np.float32([[0, 0], [w, 0], [w, h], [0, h]]).reshape(-1, 1, 2)
    warped = cv2.perspectiveTransform(corners, H).reshape(-1, 2)
    area = cv2.contourArea(warped.astype(np.float32))
    if not cv2.isContourConvex(warped.astype(np.float32).reshape(-1, 1, 2)):
        return False
    return 0.4 * w * h < area < 2.5 * w * h


def align(reference_bgr: np.ndarray, moving_bgr: np.ndarray) -> AlignResult:
    """คืนภาพ moving ที่ถูก warp ให้อยู่ในพิกัดเดียวกับ reference"""
    h, w = reference_bgr.shape[:2]
    moving_rs = cv2.resize(moving_bgr, (w, h)) if moving_bgr.shape[:2] != (h, w) else moving_bgr

    ref_s, s = _resize_max(reference_bgr)
    mov_s, _ = _resize_max(moving_rs)
    g1 = cv2.cvtColor(ref_s, cv2.COLOR_BGR2GRAY)
    g2 = cv2.cvtColor(mov_s, cv2.COLOR_BGR2GRAY)

    orb = cv2.ORB_create(nfeatures=5000)
    k1, d1 = orb.detectAndCompute(g1, None)
    k2, d2 = orb.detectAndCompute(g2, None)
    if d1 is not None and d2 is not None and len(k1) > 20 and len(k2) > 20:
        matcher = cv2.BFMatcher(cv2.NORM_HAMMING)
        pairs = matcher.knnMatch(d2, d1, k=2)
        good = [m for m, *n in pairs if n and m.distance < 0.75 * n[0].distance]
        if len(good) >= 15:
            src = np.float32([k2[m.queryIdx].pt for m in good]).reshape(-1, 1, 2) / s
            dst = np.float32([k1[m.trainIdx].pt for m in good]).reshape(-1, 1, 2) / s
            H, mask = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)
            if H is not None and _homography_ok(H, w, h):
                inl = int(mask.sum())
                score = float(min(1.0, inl / max(30, len(good)) * 1.2))
                aligned = cv2.warpPerspective(moving_rs, H, (w, h), borderMode=cv2.BORDER_REPLICATE)
                return AlignResult(aligned, H, round(score, 3), "orb_homography", inl)

    # สำรอง: ECC
    try:
        warp = np.eye(2, 3, dtype=np.float32)
        crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 100, 1e-5)
        cc, warp = cv2.findTransformECC(g1.astype(np.float32), g2.astype(np.float32), warp,
                                        cv2.MOTION_EUCLIDEAN, crit, None, 5)
        warp[:, 2] /= s
        aligned = cv2.warpAffine(moving_rs, warp, (w, h), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP,
                                 borderMode=cv2.BORDER_REPLICATE)
        Hm = np.vstack([cv2.invertAffineTransform(warp), [0, 0, 1]])
        return AlignResult(aligned, Hm, round(float(max(0.0, cc)) * 0.8, 3), "ecc")
    except cv2.error:
        return AlignResult(moving_rs, np.eye(3), 0.0, "none")


def image_quality(img_bgr: np.ndarray) -> tuple[float, str]:
    """คะแนนคุณภาพภาพ 0–1 (ความคมชัด + ความสว่าง) และข้อความแนะนำ"""
    g = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    g, _ = _resize_max(g, 1024)
    sharp = cv2.Laplacian(g, cv2.CV_64F).var()
    bright = float(g.mean())
    s_sharp = min(1.0, sharp / 150.0)
    s_bright = 1.0 - min(1.0, abs(bright - 128) / 128)
    score = round(0.7 * s_sharp + 0.3 * s_bright, 3)
    notes = []
    if s_sharp < 0.35:
        notes.append("ภาพเบลอ")
    if bright < 50:
        notes.append("มืดเกินไป")
    elif bright > 215:
        notes.append("สว่างเกินไป/แสงสะท้อน")
    return score, ", ".join(notes)
