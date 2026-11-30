"""ที่เก็บไฟล์: local disk (ค่าเริ่มต้น) หรือ Supabase Storage"""
from __future__ import annotations

import uuid
from pathlib import Path

import cv2
import httpx
import numpy as np

from ..config import settings


def _key(prefix: str, ext: str) -> str:
    return f"{prefix.strip('/')}/{uuid.uuid4().hex}{ext}"


def save_bytes(data: bytes, prefix: str, ext: str, content_type: str = "application/octet-stream") -> str:
    """บันทึกไฟล์และคืน URL สาธารณะ"""
    key = _key(prefix, ext)
    if settings.STORAGE_BACKEND == "supabase":
        url = f"{settings.SUPABASE_URL}/storage/v1/object/{settings.SUPABASE_BUCKET}/{key}"
        r = httpx.post(url, content=data, headers={
            "Authorization": f"Bearer {settings.SUPABASE_SERVICE_KEY}",
            "Content-Type": content_type, "x-upsert": "true"}, timeout=60)
        r.raise_for_status()
        return f"{settings.SUPABASE_URL}/storage/v1/object/public/{settings.SUPABASE_BUCKET}/{key}"
    path = settings.STORAGE_DIR / key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return f"/files/{key}"


def save_image(img_bgr: np.ndarray, prefix: str, quality: int = 90) -> str:
    ok, buf = cv2.imencode(".jpg", img_bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise ValueError("encode image failed")
    return save_bytes(buf.tobytes(), prefix, ".jpg", "image/jpeg")


def load_bytes(url: str) -> bytes:
    if url.startswith("/files/"):
        return (settings.STORAGE_DIR / url[len("/files/"):]).read_bytes()
    return httpx.get(url, timeout=60).content


def load_image(url: str) -> np.ndarray:
    arr = np.frombuffer(load_bytes(url), np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"cannot decode image {url}")
    return img


def local_path(url: str) -> Path | None:
    if url.startswith("/files/"):
        return settings.STORAGE_DIR / url[len("/files/"):]
    return None


def decode_upload(data: bytes, max_side: int = 1920) -> np.ndarray:
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("ไฟล์ไม่ใช่รูปภาพที่รองรับ")
    h, w = img.shape[:2]
    s = min(1.0, max_side / max(h, w))
    if s < 1:
        img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    return img
