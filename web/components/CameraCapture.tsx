"use client";

import { useEffect, useRef, useState } from "react";
import AngleGuide, { GUIDE_TIPS } from "@/components/AngleGuide";

/**
 * กล้องถ่ายภาพพร้อมกรอบนำทาง
 * - กรอบเส้นรูปทรงรถของแต่ละมุม: ให้คนถ่ายขยับจนตัวรถพอดีกรอบ กันถ่ายผิดจุด/ผิดมุม
 * - Ghost Overlay (ตอนคืนรถ): ซ้อนภาพก่อนเช่ามุมเดียวกันแบบโปร่งใส ให้ถ่ายซ้ำในมุม/ระยะเดิม
 * - ช่องมองภาพเป็น 4:3 และภาพที่บันทึกถูกครอปตรงกับที่เห็นในกรอบ
 * ถ้าเปิดกล้องไม่ได้ (เช่น ไม่ใช่ HTTPS) จะใช้การเลือกไฟล์/กล้องของมือถือแทน
 */
export default function CameraCapture({ angle, ghostUrl, onCapture, onClose, title }: {
  angle: string; ghostUrl?: string; title: string; onCapture: (f: Blob) => void; onClose: () => void;
}) {
  const video = useRef<HTMLVideoElement>(null);
  const [err, setErr] = useState<string | null>(null);
  const [ready, setReady] = useState(false);
  const [opacity, setOpacity] = useState(0.35);
  const [showGuide, setShowGuide] = useState(true);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let stream: MediaStream | null = null;
    (async () => {
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: "environment" }, width: { ideal: 1920 }, height: { ideal: 1440 } }, audio: false,
        });
        if (video.current) { video.current.srcObject = stream; await video.current.play(); setReady(true); }
      } catch {
        setErr("ไม่สามารถเปิดกล้องได้ (ต้องใช้ HTTPS หรือ localhost) — กด \"เลือกไฟล์\" เพื่อใช้กล้องมือถือแทน โดยถ่ายให้รถพอดีกับกรอบตัวอย่างด้านบน");
      }
    })();
    return () => stream?.getTracks().forEach((t) => t.stop());
  }, []);

  /** ครอปเฟรมกล้องให้เป็น 4:3 ตรงกลาง ให้ตรงกับช่องมองภาพ */
  const snap = () => {
    const v = video.current!;
    const vw = v.videoWidth, vh = v.videoHeight, target = 4 / 3;
    let sw = vw, sh = vh;
    if (vw / vh > target) sw = vh * target; else sh = vw / target;
    const c = document.createElement("canvas");
    c.width = Math.round(sw); c.height = Math.round(sh);
    c.getContext("2d")!.drawImage(v, (vw - sw) / 2, (vh - sh) / 2, sw, sh, 0, 0, c.width, c.height);
    c.toBlob((b) => b && onCapture(b), "image/jpeg", 0.92);
  };

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-black text-white">
      <div className="flex items-center justify-between px-4 py-3">
        <div>
          <div className="text-xs text-white/60">ถ่ายภาพมุม</div>
          <div className="text-lg font-semibold">{title}</div>
        </div>
        <button onClick={onClose} className="rounded-full bg-white/10 px-4 py-1.5 text-sm">ปิด</button>
      </div>

      <div className="flex flex-1 items-center justify-center overflow-hidden px-2">
        {/* ช่องมองภาพ 4:3 */}
        <div className="relative aspect-[4/3] w-full max-w-[min(100%,calc((100vh-220px)*4/3))] overflow-hidden rounded-2xl bg-slate-900">
          {!err && <video ref={video} playsInline muted className="absolute inset-0 h-full w-full object-cover" />}
          {ghostUrl && !err && (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={ghostUrl} alt="" style={{ opacity }} className="pointer-events-none absolute inset-0 h-full w-full object-cover" />
          )}
          {showGuide && <AngleGuide angle={angle} className="pointer-events-none absolute inset-0 h-full w-full drop-shadow-[0_0_2px_rgba(0,0,0,.8)]" />}
          {/* มุมกรอบ */}
          {["left-3 top-3 border-l-4 border-t-4", "right-3 top-3 border-r-4 border-t-4", "left-3 bottom-3 border-l-4 border-b-4", "right-3 bottom-3 border-r-4 border-b-4"].map((c) => (
            <div key={c} className={`pointer-events-none absolute h-8 w-8 rounded-sm border-white/90 ${c}`} />
          ))}
          {err && <div className="absolute inset-x-4 bottom-4 rounded-xl bg-black/70 p-3 text-center text-sm text-white/90">{err}</div>}
          {!err && !ready && <div className="absolute inset-0 grid place-items-center text-sm text-white/70">กำลังเปิดกล้อง…</div>}
        </div>
      </div>

      <div className="px-4 pb-5 pt-3">
        <p className="mx-auto mb-3 max-w-xl rounded-xl bg-white/10 px-4 py-2 text-center text-sm">
          📐 {GUIDE_TIPS[angle] ?? "จัดให้ตัวรถพอดีกับกรอบ"} — ขยับจนรถทับเส้นประพอดี
        </p>
        <div className="mx-auto flex max-w-xl flex-wrap items-center justify-center gap-4">
          <label className="flex items-center gap-2 text-xs text-white/80">
            <input type="checkbox" checked={showGuide} onChange={(e) => setShowGuide(e.target.checked)} /> กรอบนำทาง
          </label>
          {ghostUrl && !err && (
            <label className="flex items-center gap-2 text-xs text-white/80">
              ภาพก่อนเช่า
              <input type="range" min={0} max={0.8} step={0.05} value={opacity} onChange={(e) => setOpacity(+e.target.value)} />
            </label>
          )}
        </div>
        <div className="mt-3 flex items-center justify-center gap-5">
          <button onClick={() => fileRef.current?.click()} className="rounded-full bg-white/10 px-5 py-2 text-sm">เลือกไฟล์</button>
          {!err && <button onClick={snap} disabled={!ready} className="h-16 w-16 rounded-full border-4 border-white bg-white/30 disabled:opacity-40" aria-label="ถ่ายภาพ" />}
          <div className="w-[88px]" />
          <input ref={fileRef} type="file" accept="image/*" capture="environment" hidden
            onChange={(e) => { const f = e.target.files?.[0]; if (f) onCapture(f); }} />
        </div>
      </div>
    </div>
  );
}
