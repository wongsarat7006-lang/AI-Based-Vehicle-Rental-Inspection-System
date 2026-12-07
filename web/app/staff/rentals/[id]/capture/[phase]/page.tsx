"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import AddDamageModal from "@/components/AddDamageModal";
import CameraCapture from "@/components/CameraCapture";
import AngleGuide, { GUIDE_TIPS } from "@/components/AngleGuide";
import { Badge, BoxImage, ErrorBox, Loading, Shell } from "@/components/ui";
import { Icon } from "@/components/icons";

/** ย่อภาพจากกล้องมือถือ (บางรุ่น 10–25MB) ให้ด้านยาวไม่เกิน 2560px ก่อนอัปโหลด — เร็วขึ้นบนเน็ตมือถือ
 *  และละเอียดพอสำหรับ AI (โมเดลย่อเหลือ 640px อยู่แล้ว) */
async function shrink(blob: Blob, maxSide = 2560): Promise<Blob> {
  try {
    const bmp = await createImageBitmap(blob);
    const k = Math.min(1, maxSide / Math.max(bmp.width, bmp.height));
    if (k === 1 && blob.size < 4 * 1024 * 1024) { bmp.close(); return blob; }
    const c = document.createElement("canvas");
    c.width = Math.round(bmp.width * k); c.height = Math.round(bmp.height * k);
    c.getContext("2d")!.drawImage(bmp, 0, 0, c.width, c.height);
    bmp.close();
    return await new Promise<Blob>((res) => c.toBlob((b) => res(b ?? blob), "image/jpeg", 0.9));
  } catch {
    return blob; // เบราว์เซอร์เก่าที่ไม่รองรับ createImageBitmap
  }
}

export default function Capture() {
  const { id, phase } = useParams<{ id: string; phase: "pre" | "post" }>();
  const router = useRouter();
  const [r, setR] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);
  const [cam, setCam] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [form, setForm] = useState({ mileage: "", fuel: 100, notes: "" });

  const load = useCallback(async () => {
    try {
      const d = await api(`/api/rentals/${id}`);
      setR(d);
      setForm((f) => ({
        mileage: f.mileage || String((phase === "pre" ? d.pickup_mileage : d.return_mileage) ?? ""),
        fuel: (phase === "pre" ? d.pickup_fuel : d.return_fuel) ?? f.fuel,
        notes: f.notes || (phase === "pre" ? d.pickup_notes : d.return_notes) || "",
      }));
    } catch (e: any) { setErr(e.message); }
  }, [id, phase]);
  useEffect(() => { load(); }, [load]);

  const upload = async (angle: string, raw: Blob) => {
    setCam(null); setBusy(angle); setErr(null);
    try {
      const file = await shrink(raw);
      const fd = new FormData();
      fd.append("phase", phase); fd.append("angle", angle); fd.append("file", file, `${angle}.jpg`);
      await api(`/api/rentals/${id}/images`, { method: "POST", body: fd });
      await load();
    } catch (e: any) { setErr(e.message); } finally { setBusy(null); }
  };

  const toggleDet = async (did: number, rejected: boolean) => {
    try { await api(`/api/detections/${did}`, { method: "PATCH", json: { is_rejected: rejected } }); } catch (e: any) { setErr(e.message); }
    load();
  };
  const removeDet = async (did: number) => {
    try { await api(`/api/detections/${did}`, { method: "DELETE" }); } catch (e: any) { setErr(e.message); }
    load();
  };
  const [adding, setAdding] = useState<string | null>(null);

  const submit = async (draft: boolean) => {
    if (!draft) {
      const warn = (r?.angles ?? []).filter((a: any) => r.images[phase][a.code]?.quality_note)
        .map((a: any) => `• ${a.label}: ${r.images[phase][a.code].quality_note}`);
      if (warn.length && !window.confirm(`มีภาพที่อาจถ่ายไม่ตรงมุม/คุณภาพต่ำ:\n${warn.join("\n")}\n\nยืนยันว่าตรวจดูแล้วและต้องการดำเนินการต่อ?`)) return;
    }
    setBusy("submit"); setErr(null);
    const body = { mileage: form.mileage ? +form.mileage : null, fuel: form.fuel, notes: form.notes, draft };
    try {
      if (phase === "pre") {
        await api(`/api/rentals/${id}/pre/complete`, { method: "POST", json: body });
        if (!draft) router.push(`/staff/rentals/${id}/handover`); else await load();
      } else {
        await api(`/api/rentals/${id}/post/process`, { method: "POST", json: body });
        router.push(`/staff/rentals/${id}/review`);
      }
    } catch (e: any) { setErr(e.message); } finally { setBusy(null); }
  };

  if (!r) return <Shell><ErrorBox error={err} />{!err && <Loading />}</Shell>;
  const imgs = r.images[phase] as Record<string, any>;
  const done = r.progress[phase];
  const camAngle = r.angles.find((a: any) => a.code === cam);

  return (
    <Shell>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <Link href="/staff" className="text-sm text-brand-600">← กลับ</Link>
          <h1 className="h-page">{phase === "pre" ? "ตรวจสภาพก่อนส่งมอบรถ" : "ตรวจสภาพหลังคืนรถ"}</h1>
          <div className="text-sm text-muted">{r.vehicle.brand} {r.vehicle.model} · {r.vehicle.license_plate} · {r.customer.name}</div>
        </div>
        <Badge status={r.status} />
      </div>

      <div className="card mb-4 p-4">
        <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2 text-sm">
          <span className="chip-ai"><Icon name="sparkle" className="h-3 w-3" />ถ่ายแล้ว {done}/8 จุด</span>
          <span className="text-muted">{phase === "post" ? "ใช้ภาพก่อนเช่าเป็น Ghost Overlay ช่วยจัดมุม" : "ระบบตรวจจับร่องรอยเดิมเป็น baseline ทันที"}</span>
        </div>
        <div className="flex gap-1.5">
          {r.angles.map((a: any) => (
            <div key={a.code} className={`h-2 flex-1 rounded-full transition-all duration-500 ${imgs[a.code] ? "bg-brand-600" : "bg-slate-100"}`} title={a.label} />
          ))}
        </div>
      </div>
      <ErrorBox error={err} />

      <div className="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
        {r.angles.map((a: any) => {
          const im = imgs[a.code];
          const dets = (im?.detections ?? []) as any[];
          return (
            <div key={a.code} className="card card-hover overflow-hidden">
              <div className="flex items-center justify-between px-3 py-2 text-sm font-semibold">
                {a.label}
                {!im ? <span className="chip bg-rose-50 text-rose-700">จำเป็น</span>
                  : <span className={im.quality_score < 0.35 ? "chip-new" : "chip-ok"}>คุณภาพ {(im.quality_score * 100).toFixed(0)}%</span>}
              </div>
              {im ? (
                <BoxImage url={im.url} width={im.width} height={im.height} className="mx-3 rounded-lg"
                  boxes={dets.filter((d) => !d.is_rejected).map((d) => ({ bbox: d.bbox, label: `${d.damage_label} ${(d.confidence * 100).toFixed(0)}%`, color: "#f59e0b" }))} />
              ) : (
                <button onClick={() => setCam(a.code)} disabled={!!busy} className="relative mx-3 block aspect-[4/3] w-[calc(100%-1.5rem)] rounded-lg bg-brand-50 text-brand-400">
                  <AngleGuide angle={a.code} className="absolute inset-0 h-full w-full" color="#5b78d8" strokeWidth={4} grid={false} />
                  <span className="absolute inset-x-0 bottom-1 text-center text-[11px] text-brand-600">แตะเพื่อถ่ายตามกรอบ</span>
                </button>
              )}
              {im?.quality_note && <div className="mx-3 mt-2 rounded-lg bg-rose-50 px-2 py-1 text-xs text-rose-700">⚠ {im.quality_note} — ควรถ่ายซ้ำ</div>}
              {!im && <div className="px-3 pt-2 text-[11px] leading-snug text-muted">{GUIDE_TIPS[a.code]}</div>}
              {phase === "pre" && dets.length > 0 && (
                <ul className="px-3 pt-2 text-xs">
                  {dets.map((d) => (
                    <li key={d.detection_id} className="flex items-center justify-between py-0.5">
                      <span className={d.is_rejected ? "text-slate-400 line-through" : ""}>
                        {d.damage_label} {d.width_mm?.toFixed(0)}×{d.height_mm?.toFixed(0)} มม.{d.source === "staff" && <span className="text-slate-400"> · เพิ่มเอง</span>}
                      </span>
                      {d.source === "staff"
                        ? <button className="text-rose-600" onClick={() => removeDet(d.detection_id)}>ลบ</button>
                        : <button className="text-brand-600" onClick={() => toggleDet(d.detection_id, !d.is_rejected)}>{d.is_rejected ? "คืนค่า" : "ไม่ใช่รอย"}</button>}
                    </li>
                  ))}
                </ul>
              )}
              {phase === "pre" && im && (
                <button className="px-3 pt-2 text-xs text-brand-600" disabled={!!busy} onClick={() => setAdding(a.code)}>+ เพิ่มรอยเดิมที่ AI ไม่พบ</button>
              )}
              <div className="p-3">
                <button className="btn-ghost w-full" disabled={!!busy} onClick={() => setCam(a.code)}>
                  {busy === a.code ? "กำลังวิเคราะห์…" : im ? "ถ่ายใหม่" : "ถ่ายภาพ"}
                </button>
              </div>
            </div>
          );
        })}
      </div>

      <div className="card mt-4 grid gap-3 p-4 md:grid-cols-3">
        <div><label className="label">เลขไมล์ (กม.)</label>
          <input className="input" inputMode="numeric" value={form.mileage} onChange={(e) => setForm({ ...form, mileage: e.target.value.replace(/\D/g, "") })} /></div>
        <div><label className="label">น้ำมัน/แบตเตอรี่คงเหลือ: {form.fuel}%</label>
          <input type="range" className="w-full" min={0} max={100} step={5} value={form.fuel} onChange={(e) => setForm({ ...form, fuel: +e.target.value })} /></div>
        <div><label className="label">หมายเหตุสภาพทั่วไป</label>
          <input className="input" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} placeholder="เช่น ภายในสะอาด อุปกรณ์ครบ" /></div>
        <div className="flex gap-2 md:col-span-3 md:justify-end">
          {phase === "pre" && <button className="btn-ghost" disabled={!!busy} onClick={() => submit(true)}>บันทึกฉบับร่าง</button>}
          <button className="btn-primary" disabled={!!busy || done < 8} onClick={() => submit(false)}>
            {busy === "submit" ? "กำลังประมวลผล…" : phase === "pre" ? "ยืนยันผลตรวจก่อนเช่า" : "ประมวลผลและเปรียบเทียบด้วย AI"}
          </button>
        </div>
      </div>

      {cam && (
        <CameraCapture angle={cam} title={camAngle?.label ?? cam} onClose={() => setCam(null)} onCapture={(f) => upload(cam, f)}
          ghostUrl={phase === "post" ? r.images.pre[cam]?.url : undefined} />
      )}
      {adding && imgs[adding] && (
        <AddDamageModal img={imgs[adding]} title={`เพิ่มรอยเดิม · ${r.angles.find((a: any) => a.code === adding)?.label}`}
          onClose={() => setAdding(null)}
          onSave={async (d) => { await api(`/api/images/${imgs[adding].image_id}/detections`, { method: "POST", json: d }); await load(); }} />
      )}
    </Shell>
  );
}
