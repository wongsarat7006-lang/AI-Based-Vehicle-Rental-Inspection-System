"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { api, baht, dt, SEV_CLS } from "@/lib/api";
import AddDamageModal, { NewDamage } from "@/components/AddDamageModal";
import CustomerLink from "@/components/CustomerLink";
import CarDiagram from "@/components/CarDiagram";
import { Badge, BoxImage, ErrorBox, Loading, Shell } from "@/components/ui";

/** ตรวจสอบและยืนยันผลการตรวจสภาพคืนรถ (หน้าจอ 3.10–3.12) */
export default function Review() {
  const { id } = useParams<{ id: string }>();
  const [r, setR] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => api(`/api/rentals/${id}`).then(setR).catch((e) => setErr(e.message)), [id]);
  useEffect(() => { load(); }, [load]);

  const act = async (fn: () => Promise<any>) => {
    setBusy(true); setErr(null);
    try { const d = await fn(); if (d?.rental_id) setR(d); else await load(); } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  const patchComp = (cid: number, body: any) => act(() => api(`/api/comparisons/${cid}`, { method: "PATCH", json: body }));
  const patchAsm = (aid: number, body: any) => act(() => api(`/api/assessments/${aid}`, { method: "PATCH", json: body }));
  const confirm = () => act(() => api(`/api/rentals/${id}/post/confirm`, { method: "POST" }));
  const [addAngle, setAddAngle] = useState<string | null>(null);
  const addDamage = async (angle: string, d: NewDamage) => { setR(await api(`/api/rentals/${id}/comparisons`, { method: "POST", json: { angle, ...d } })); };
  const removeComp = (cid: number) => {
    if (!window.confirm("ลบรายการนี้? รายการความเสียหายที่เพิ่มเองจะถูกลบและกู้คืนไม่ได้")) return;
    act(() => api(`/api/comparisons/${cid}`, { method: "DELETE" }));
  };
  const reprocess = () => act(() => api(`/api/rentals/${id}/post/process`, { method: "POST", json: { mileage: r.return_mileage, fuel: r.return_fuel, notes: r.return_notes } }).then((x) => x.rental));

  if (!r) return (
    <Shell>
      {err ? (
        <div className="space-y-3">
          <ErrorBox error={err} />
          <button className="btn-ghost" onClick={load}>ลองใหม่</button>
        </div>
      ) : <Loading />}
    </Shell>
  );
  const comps = r.comparisons as any[];
  const newOnes = comps.filter((c) => c.is_new_damage);
  const ret = r.reports.return;
  const labelOf = (code: string) => r.angles.find((a: any) => a.code === code)?.label ?? code;
  const anglesWithFinds = r.angles.filter((a: any) => r.images.aligned[a.code] && comps.some((c) => c.angle === a.code));
  const anglesClean = r.angles.filter((a: any) => r.images.aligned[a.code] && !comps.some((c) => c.angle === a.code));

  return (
    <Shell>
      <Link href="/staff" className="text-sm text-brand-600">← กลับ</Link>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="h-page">ตรวจสอบและยืนยันผลการคืนรถ</h1>
          <div className="text-sm text-muted">{r.vehicle.brand} {r.vehicle.model} · {r.vehicle.license_plate} · {r.customer.name}</div>
        </div>
        <div className="flex gap-2"><Badge status={r.status} />{ret && <Badge status={ret.status} />}</div>
      </div>
      <ErrorBox error={err} />

      <section className="card mt-4 grid items-center gap-4 p-4 md:grid-cols-[280px_1fr]">
        <CarDiagram diagram={r.diagram} mode="return"
          onPick={(a) => document.getElementById(`angle-${a}`)?.scrollIntoView({ behavior: "smooth", block: "start" })} />
        <div>
          <h2 className="mb-2 font-semibold">ตำแหน่งความเสียหายบนตัวรถ</h2>
          <ol className="space-y-1 text-sm">
            {r.diagram.new.map((m: any) => (
              <li key={m.no} className="flex items-center gap-2">
                <span className="grid h-5 w-5 place-items-center rounded-full bg-rose-600 text-[10px] font-bold text-white">{m.no}</span>
                {m.label} · {labelOf(m.angle)}
              </li>
            ))}
            {!r.diagram.new.length && <li className="text-slate-400">ไม่พบความเสียหายใหม่</li>}
          </ol>
          <p className="mt-2 text-xs text-muted">กดที่แผนผังเพื่อเลื่อนไปดูภาพมุมนั้น</p>
        </div>
      </section>

      {/* ส่วนที่ 1: ภาพเปรียบเทียบ */}
      <section className="mt-4 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-semibold text-brand-700">ส่วนที่ 1 · ภาพก่อนเช่า / หลังคืนรถ (จัดตำแหน่งแล้ว)</h2>
          {r.status === "post_inspected" && (
            <select className="input w-auto py-1.5 text-sm" value="" disabled={busy}
              onChange={(e) => e.target.value && setAddAngle(e.target.value)}>
              <option value="">+ เพิ่มความเสียหายที่ AI ไม่พบ…</option>
              {r.angles.filter((a: any) => r.images.aligned[a.code]).map((a: any) => <option key={a.code} value={a.code}>{a.label}</option>)}
            </select>
          )}
        </div>
        {anglesWithFinds.map((a: any) => {
          const pre = r.images.pre[a.code];
          const al = r.images.aligned[a.code];
          const cs = comps.filter((c) => c.angle === a.code);
          return (
            <div key={a.code} id={`angle-${a.code}`} className="card scroll-mt-20 p-4">
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-sm">
                <span className="font-semibold">{a.label}</span>
                <span className="text-xs text-muted">
                  Alignment {al.alignment_score != null ? `${(al.alignment_score * 100).toFixed(0)}%` : "-"}
                  {al.alignment_score != null && al.alignment_score < 0.3 && <span className="ml-1 text-rose-600">มุมต่างมาก ควรตรวจด้วยตา</span>}
                  {" · "}ใหม่ {cs.filter((c) => c.is_new_damage).length} · เดิม {cs.filter((c) => !c.is_new_damage).length}
                </span>
              </div>
              <div className="grid gap-3 md:grid-cols-2">
                {pre ? <BoxImage url={pre.url} width={pre.width} height={pre.height}
                  boxes={pre.detections.filter((d: any) => !d.is_rejected).map((d: any) => ({ bbox: d.bbox, color: "#94a3b8", dashed: true, label: "เดิม" }))} />
                  : <div className="grid place-items-center rounded-xl bg-slate-100 text-sm text-slate-400">ไม่มีภาพก่อนเช่า</div>}
                <BoxImage url={al.url} width={al.width} height={al.height}
                  boxes={cs.filter((c) => c.post_detection).map((c) => ({
                    bbox: c.post_detection.bbox, color: c.is_new_damage ? "#ef4444" : "#94a3b8",
                    label: `${c.is_new_damage ? "ใหม่: " : ""}${c.damage_label} ${(c.post_detection.confidence * 100).toFixed(0)}%`,
                  }))} />
              </div>
            </div>
          );
        })}
        {anglesClean.length > 0 && (
          <div className="card p-4">
            <div className="mb-2 text-sm font-semibold text-emerald-700">มุมที่ไม่พบความผิดปกติ ({anglesClean.length})</div>
            <div className="grid grid-cols-2 gap-2 md:grid-cols-4">
              {anglesClean.map((a: any) => (
                <div key={a.code}><BoxImage url={r.images.aligned[a.code].url} boxes={[]} />
                  <div className="mt-1 text-xs text-muted">{a.label}</div></div>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* ส่วนที่ 2: รายการ + ประเมินราคา */}
      <section className="card mt-6 overflow-x-auto p-4">
        <h2 className="mb-3 font-semibold text-brand-700">ส่วนที่ 2 · รายการความเสียหายและการประเมินค่าเสียหาย</h2>
        <table className="w-full min-w-[820px]">
          <thead><tr>{["จุด", "ประเภท", "ขนาด", "สถานะ", "ระดับ", "ราคาอ้างอิง", "ค่าเสียหาย (ปรับได้)", "ผู้เช่าจ่าย", ""].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
          <tbody>
            {comps.map((c) => {
              const a = c.assessment;
              const rejected = a?.status === "rejected";
              return (
                <tr key={c.comparison_id} className={rejected ? "opacity-40" : ""}>
                  <td className="td">{labelOf(c.angle)}</td>
                  <td className="td">{c.damage_label}<div className="text-xs text-slate-400">
                    {c.post_detection?.source === "staff" ? "พนักงานเพิ่ม" : `AI ${(c.post_detection?.confidence * 100 || 0).toFixed(0)}%`}</div></td>
                  <td className="td text-xs">{c.post_detection ? `${c.post_detection.width_mm?.toFixed(0)}×${c.post_detection.height_mm?.toFixed(0)} มม.` : "-"}</td>
                  <td className="td">
                    <select className="input py-1" value={c.is_new_damage ? "new" : "old"} disabled={busy}
                      onChange={(e) => patchComp(c.comparison_id, { is_new_damage: e.target.value === "new" })}>
                      <option value="new">ความเสียหายใหม่</option><option value="old">มีอยู่เดิม</option>
                    </select>
                  </td>
                  <td className="td">
                    {c.is_new_damage ? (
                      <select className={`input py-1 ${SEV_CLS[c.severity]}`} value={c.severity} disabled={busy}
                        onChange={(e) => patchComp(c.comparison_id, { severity: e.target.value })}>
                        <option value="minor">เล็กน้อย</option><option value="moderate">ปานกลาง</option><option value="severe">รุนแรง</option>
                      </select>
                    ) : <span className="text-xs text-slate-400">-</span>}
                  </td>
                  <td className="td text-xs">{a?.reference ? `${baht(a.reference.price_min)} – ${baht(a.reference.price_max)}` : "-"}</td>
                  <td className="td">
                    {a ? <input key={`${a.assessment_id}-${a.adjusted_cost}-${a.estimated_cost}`} className="input w-28 py-1" type="number" min={0}
                      defaultValue={a.adjusted_cost ?? a.estimated_cost} disabled={busy || rejected}
                      onBlur={(e) => { const v = +e.target.value; if (Number.isFinite(v) && v >= 0 && v !== (a.adjusted_cost ?? a.estimated_cost)) patchAsm(a.assessment_id, { adjusted_cost: v }); }} /> : "-"}
                    {a?.adjusted_cost != null && <div className="text-xs text-slate-400">AI เสนอ {baht(a.estimated_cost)}</div>}
                  </td>
                  <td className="td font-semibold">{a ? baht(a.customer_responsibility) : "-"}</td>
                  <td className="td">
                    {c.post_detection?.source === "staff"
                      ? <button className="text-xs text-rose-600" disabled={busy || r.status !== "post_inspected"} onClick={() => removeComp(c.comparison_id)}>ลบ</button>
                      : a && <button className="text-xs text-rose-600" disabled={busy}
                        onClick={() => patchAsm(a.assessment_id, { status: rejected ? "pending" : "rejected" })}>{rejected ? "คืนค่า" : "ไม่คิดเงิน"}</button>}
                  </td>
                </tr>
              );
            })}
            {!comps.length && <tr><td colSpan={9} className="td py-8 text-center text-slate-400">ยังไม่มีผลการเปรียบเทียบ</td></tr>}
          </tbody>
        </table>
      </section>

      {/* ส่วนที่ 3: สรุป + ยืนยัน */}
      <section className="mt-6 grid gap-4 md:grid-cols-3">
        <div className="card p-4 md:col-span-2">
          <h2 className="mb-3 font-semibold text-brand-700">ส่วนที่ 3 · สรุปค่าเสียหายและความคุ้มครอง</h2>
          <div className="mb-3 grid grid-cols-2 gap-3 text-sm md:grid-cols-4">
            <div><div className="label">ความคุ้มครอง</div>{r.coverage?.name ?? "ไม่มี"}</div>
            <div><div className="label">Excess</div>{r.coverage && r.coverage.type !== "none" ? baht(r.coverage.excess) : "-"}</div>
            <div><div className="label">ระยะทางที่ใช้</div>{r.return_mileage && r.pickup_mileage ? `${(r.return_mileage - r.pickup_mileage).toLocaleString()} กม.` : "-"}</div>
            <div><div className="label">น้ำมัน รับ/คืน</div>{r.pickup_fuel ?? "-"}% / {r.return_fuel ?? "-"}%</div>
          </div>
          {r.liability ? (
            <div className="rounded-xl bg-slate-50 p-4 text-sm">
              <ol className="list-decimal space-y-1 pl-5">{r.liability.steps.map((s: string) => <li key={s}>{s}</li>)}</ol>
              <div className="mt-3 flex flex-wrap gap-6">
                <div><div className="label">ค่าเสียหายรวม</div><div className="text-lg font-bold">{baht(r.liability.total_damage)}</div></div>
                <div><div className="label">ความคุ้มครองรับภาระ</div><div className="text-lg font-bold text-emerald-600">{baht(r.liability.covered)}</div></div>
                <div><div className="label">แนะนำให้ผู้เช่ารับผิดชอบ</div><div className="text-2xl font-bold text-rose-600">{baht(r.liability.customer_pays)}</div></div>
              </div>
            </div>
          ) : <div className="text-sm text-slate-400">ไม่พบความเสียหายใหม่</div>}
          <p className="mt-2 text-xs text-muted">พบความเสียหายใหม่ {newOnes.length} จุด · ผลจาก AI เป็นข้อเสนอแนะ พนักงานปรับแก้ได้ก่อนยืนยัน</p>
        </div>
        <div className="card space-y-3 p-4">
          <h2 className="font-semibold text-brand-700">ยืนยันผลและส่งให้ลูกค้า</h2>
          <button className="btn-primary w-full" disabled={busy || r.status !== "post_inspected"} onClick={confirm}>
            {ret?.status === "pending_signature" ? "ยืนยันผลอีกครั้ง (อัปเดตรายงาน)" : "ยืนยันผลการตรวจ"}
          </button>
          <button className="btn-ghost w-full" disabled={busy || r.status !== "post_inspected"} onClick={reprocess}>ประมวลผล AI ใหม่</button>
          <Link className="btn-ghost w-full" href={`/staff/rentals/${id}/capture/post`}>ถ่ายภาพคืนรถใหม่</Link>
          {ret && (
            <>
              <a className="btn-ghost w-full" href={ret.pdf_url} target="_blank">รายงาน PDF</a>
              {ret.status === "signed" ? (
                <div className="rounded-xl bg-emerald-50 p-3 text-sm text-emerald-700">ลูกค้าลงนามแล้ว {dt(ret.signature?.signed_at)} · ปิดงาน ✓</div>
              ) : <CustomerLink url={r.customer_link} />}
            </>
          )}
        </div>
      </section>
      {addAngle && r.images.aligned[addAngle] && (
        <AddDamageModal img={r.images.aligned[addAngle]} title={`เพิ่มความเสียหายใหม่ · ${labelOf(addAngle)}`}
          onClose={() => setAddAngle(null)} onSave={(d) => addDamage(addAngle, d)} />
      )}
    </Shell>
  );
}
