"use client";

import { PointerEvent, useRef, useState } from "react";

export const DAMAGE_TYPES: Record<string, string> = {
  scratch: "รอยขีดข่วน", dent: "รอยบุบ", crack: "รอยแตกร้าว", glass_shatter: "กระจกแตก", lamp_broken: "ไฟแตก",
};

type Img = { url: string; width: number; height: number };
export type NewDamage = { damage_type: string; bbox: [number, number, number, number] };

/** ลากกรอบบนภาพเพื่อเพิ่มความเสียหายที่ AI ตรวจไม่พบ — bbox ที่ส่งออกเป็นพิกเซลของภาพต้นฉบับ */
export default function AddDamageModal({ img, title, onClose, onSave }: {
  img: Img; title: string; onClose: () => void; onSave: (d: NewDamage) => Promise<void>;
}) {
  const box = useRef<HTMLDivElement>(null);
  const [start, setStart] = useState<[number, number] | null>(null);
  const [rect, setRect] = useState<[number, number, number, number] | null>(null);
  const [type, setType] = useState("scratch");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  // แปลงตำแหน่ง pointer เป็นพิกัดภาพจริง
  const pt = (e: PointerEvent): [number, number] => {
    const r = box.current!.getBoundingClientRect();
    const x = Math.min(Math.max(e.clientX - r.left, 0), r.width) * (img.width / r.width);
    const y = Math.min(Math.max(e.clientY - r.top, 0), r.height) * (img.height / r.height);
    return [x, y];
  };
  const down = (e: PointerEvent) => { e.currentTarget.setPointerCapture(e.pointerId); const p = pt(e); setStart(p); setRect([p[0], p[1], 0, 0]); };
  const move = (e: PointerEvent) => {
    if (!start) return;
    const [x, y] = pt(e);
    setRect([Math.min(x, start[0]), Math.min(y, start[1]), Math.abs(x - start[0]), Math.abs(y - start[1])]);
  };
  const up = () => setStart(null);

  const ok = rect && rect[2] >= 8 && rect[3] >= 8;
  const save = async () => {
    if (!ok) return;
    setBusy(true); setErr(null);
    try { await onSave({ damage_type: type, bbox: rect!.map(Math.round) as NewDamage["bbox"] }); onClose(); }
    catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };

  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-slate-900/60 p-3" onClick={onClose}>
      <div className="card max-h-[95vh] w-full max-w-3xl overflow-y-auto p-4" onClick={(e) => e.stopPropagation()}>
        <h2 className="font-semibold">{title}</h2>
        <p className="mb-3 text-xs text-muted">ลากนิ้ว/เมาส์คลุมบริเวณที่เสียหาย ระบบจะวัดขนาด จัดระดับ และประเมินราคาให้อัตโนมัติ</p>
        <div ref={box} className="relative touch-none select-none overflow-hidden rounded-xl bg-slate-200"
          onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={img.url} alt="" draggable={false} className="pointer-events-none block h-auto w-full" />
          {rect && (
            <div className="pointer-events-none absolute border-2 border-rose-500 bg-rose-500/15"
              style={{ left: `${(rect[0] / img.width) * 100}%`, top: `${(rect[1] / img.height) * 100}%`,
                width: `${(rect[2] / img.width) * 100}%`, height: `${(rect[3] / img.height) * 100}%` }} />
          )}
        </div>
        <div className="mt-3 flex flex-wrap items-end gap-2">
          <div className="min-w-40 flex-1"><label className="label">ประเภทความเสียหาย</label>
            <select className="input" value={type} onChange={(e) => setType(e.target.value)}>
              {Object.entries(DAMAGE_TYPES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select></div>
          <button className="btn-ghost" onClick={onClose}>ยกเลิก</button>
          <button className="btn-primary" disabled={!ok || busy} onClick={save}>{busy ? "กำลังบันทึก…" : "เพิ่มความเสียหาย"}</button>
        </div>
        {!ok && <p className="mt-2 text-xs text-amber-600">ยังไม่ได้ลากกรอบ</p>}
        {err && <p className="mt-2 text-sm text-rose-600">{err}</p>}
      </div>
    </div>
  );
}
