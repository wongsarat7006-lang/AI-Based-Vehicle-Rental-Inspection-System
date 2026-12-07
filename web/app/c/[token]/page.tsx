"use client";

import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { api, baht, dt, SEV_CLS } from "@/lib/api";
import SignaturePad from "@/components/SignaturePad";
import CarDiagram from "@/components/CarDiagram";
import { Badge, BoxImage, ErrorBox, Loading } from "@/components/ui";
import { Icon } from "@/components/icons";

/** หน้าลูกค้า (มือถือ) — ดูภาพรถ เลือกซื้อความคุ้มครอง เซ็นรับรถ และเปรียบเทียบก่อน-หลังคืนรถแล้วเซ็นคืนรถ */
export default function CustomerPage() {
  const { token } = useParams<{ token: string }>();
  const [d, setD] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);

  const load = useCallback(() => api(`/api/public/${token}`, { auth: false }).then(setD).catch((e) => setErr(e.message)), [token]);
  useEffect(() => { load(); }, [load]);

  if (!d) return <div className="mx-auto max-w-xl p-4"><ErrorBox error={err} />{!err && <Loading />}</div>;
  const pickup = d.reports.pickup, ret = d.reports.return;
  const showReturn = !!ret;

  return (
    <div className="page-bg min-h-screen"><div className="mx-auto max-w-xl space-y-4 p-4 pb-16">
      <header className="card-navy p-6">
        <div className="relative z-10">
          <div className="mb-2 inline-flex items-center gap-1.5 rounded-full bg-white/10 px-2.5 py-1 text-[11px]">
            <Icon name="sparkle" className="h-3 w-3 text-lime-400" />รายงานการตรวจสภาพด้วย AI · สัญญา #{d.rental_id}
          </div>
          <div className="text-xl font-bold">{d.vehicle.brand} {d.vehicle.model}</div>
          <div className="text-sm opacity-90">{d.vehicle.license_plate} · สี{d.vehicle.color}</div>
          <div className="mt-4 grid grid-cols-2 gap-3 rounded-2xl bg-white/10 p-3 text-xs">
            <div><div className="opacity-70">ผู้เช่า</div><div className="mt-0.5 font-semibold">{d.customer.name}</div></div>
            <div><div className="opacity-70">ระยะเวลาเช่า</div><div className="mt-0.5 font-semibold">{dt(d.start_date)} – {dt(d.end_date)}</div></div>
          </div>
        </div>
      </header>
      <ErrorBox error={err} />

      {d.status === "booked" && <Info>พนักงานกำลังตรวจสภาพรถก่อนส่งมอบ กรุณารอสักครู่แล้วกดรีเฟรช <button className="ml-1 underline" onClick={load}>รีเฟรช</button></Info>}

      {/* ===== ช่วงรับรถ ===== */}
      {!showReturn && pickup && (
        <>
          <PreGallery d={d} />
          <CoverageChooser d={d} token={token} onDone={setD} />
          <SignBlock title="ยืนยันรับรถ" report={pickup} token={token} onDone={setD}
            disabledReason={!d.insurance_decided_at ? "กรุณาเลือกความคุ้มครองก่อน" : undefined}
            text="ข้าพเจ้าได้ตรวจสอบภาพสภาพรถก่อนเช่าทั้ง 8 จุด และรับทราบร่องรอยเดิมที่ระบบบันทึกไว้แล้ว" />
        </>
      )}

      {d.status === "picked_up" && !ret && (
        <Info>รับรถเรียบร้อย ขอให้เดินทางปลอดภัย · เมื่อคืนรถ พนักงานจะตรวจสภาพและส่งผลให้ดูที่ลิงก์เดิมนี้
          {pickup?.pdf_url && <a className="mt-2 block font-semibold underline" href={pickup.pdf_url} target="_blank">ดาวน์โหลดรายงานรับรถ (PDF)</a>}
        </Info>
      )}

      {/* ===== ช่วงคืนรถ ===== */}
      {showReturn && <ReturnView d={d} />}
      {showReturn && (
        <SignBlock title="ยืนยันผลการตรวจคืนรถ" report={ret} token={token} onDone={setD}
          text={`ข้าพเจ้าได้ตรวจสอบภาพเปรียบเทียบ รายการความเสียหาย และยอดที่ต้องรับผิดชอบ ${baht(ret.customer_liability)} แล้ว`} />
      )}
    </div></div>
  );
}

function Info({ children }: { children: React.ReactNode }) {
  return <div className="card p-4 text-sm text-slate-600">{children}</div>;
}

function PreGallery({ d }: { d: any }) {
  const [open, setOpen] = useState<string | null>(null);
  const pre = d.images.pre;
  const total = d.angles.reduce((n: number, a: any) => n + (pre[a.code]?.detections.filter((x: any) => !x.is_rejected).length ?? 0), 0);
  return (
    <section className="card p-4">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold text-brand-700">สภาพรถก่อนเช่า</h2>
        <span className="chip-ai"><Icon name="sparkle" className="h-3 w-3" />AI ตรวจพบ {total} จุด</span>
      </div>
      <p className="mb-3 mt-1 text-xs text-muted">กรอบสีเหลือง = ร่องรอยเดิม ร่องรอยเหล่านี้จะไม่ถูกคิดค่าเสียหายตอนคืนรถ</p>
      <CarDiagram diagram={d.diagram} mode="pickup" onPick={(a) => pre[a] && setOpen(a)} className="mb-4 rounded-xl bg-slate-50 p-3" />
      <div className="grid grid-cols-2 gap-2">
        {d.angles.map((a: any) => {
          const im = pre[a.code];
          if (!im) return null;
          const n = im.detections.filter((x: any) => !x.is_rejected).length;
          return (
            <button key={a.code} onClick={() => setOpen(a.code)} className="text-left">
              <BoxImage url={im.url} width={im.width} height={im.height}
                boxes={im.detections.filter((x: any) => !x.is_rejected).map((x: any) => ({ bbox: x.bbox, color: "#f59e0b" }))} />
              <div className="mt-1 flex justify-between text-xs"><span>{a.label}</span>{n > 0 && <span className="text-amber-600">รอยเดิม {n}</span>}</div>
            </button>
          );
        })}
      </div>
      {open && (
        <div className="fixed inset-0 z-50 flex flex-col bg-black/90 p-3" onClick={() => setOpen(null)}>
          <div className="mb-2 text-right text-white">ปิด ✕</div>
          <BoxImage url={pre[open].url} width={pre[open].width} height={pre[open].height}
            boxes={pre[open].detections.filter((x: any) => !x.is_rejected).map((x: any) => ({ bbox: x.bbox, color: "#f59e0b", label: x.damage_label }))} />
        </div>
      )}
    </section>
  );
}

function CoverageChooser({ d, token, onDone }: { d: any; token: string; onDone: (x: any) => void }) {
  const [err, setErr] = useState<string | null>(null);
  const choose = async (id: number) => {
    try { onDone(await api(`/api/public/${token}/coverage`, { method: "POST", json: { coverage_id: id }, auth: false })); }
    catch (e: any) { setErr(e.message); }
  };
  return (
    <section className="card p-4">
      <h2 className="font-semibold text-brand-700">เลือกความคุ้มครอง (ประกันรถเช่า)</h2>
      <p className="mb-3 text-xs text-muted">กรณีเกิดความเสียหายระหว่างเช่า ความคุ้มครองจะจำกัดยอดที่คุณต้องจ่ายไม่เกินค่า Excess · เช่า {d.rental_days} วัน</p>
      <ErrorBox error={err} />
      <div className="space-y-2">
        {d.coverage_options.map((c: any) => {
          const sel = d.insurance_decided_at && d.coverage?.coverage_id === c.coverage_id;
          return (
            <button key={c.coverage_id} disabled={!d.can_choose_coverage} onClick={() => choose(c.coverage_id)}
              className={`flex w-full items-start gap-3 rounded-xl border-2 p-3 text-left transition duration-200 ease-snap ${sel ? "border-brand-500 bg-brand-50 shadow-[0_4px_16px_-4px_rgba(28,57,142,.3)]" : "border-slate-200 bg-white hover:border-brand-200"}`}>
              <span className={`mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full border-2 text-[11px] text-white ${sel ? "border-brand-600 bg-brand-600" : "border-slate-300"}`}>
                {sel && <Icon name="check" className="h-3 w-3" />}
              </span>
              <div className="flex-1">
                <div className="flex items-center justify-between">
                  <span className="font-semibold">{c.name}</span>
                  <span className="font-bold text-brand-700">{c.daily_price ? `+${baht(c.daily_price * d.rental_days)}` : "ไม่มีค่าใช้จ่าย"}</span>
                </div>
                <div className="mt-1 text-xs text-muted">{c.type === "none" ? "หากเกิดความเสียหาย ผู้เช่ารับผิดชอบตามจริงทั้งหมด"
                  : `จ่ายสูงสุดไม่เกิน ${baht(c.excess)} ต่อครั้ง`}{c.daily_price ? ` · ${baht(c.daily_price)}/วัน` : ""}</div>
              </div>
            </button>
          );
        })}
      </div>
    </section>
  );
}

function ReturnView({ d }: { d: any }) {
  const comps = (d.comparisons as any[]).filter((c) => c.is_new_damage && c.assessment?.status !== "rejected");
  const label = (code: string) => d.angles.find((a: any) => a.code === code)?.label ?? code;
  return (
    <>
      <section className="card p-4">
        <h2 className="font-semibold text-brand-700">ภาพเปรียบเทียบ ก่อนเช่า / หลังคืนรถ</h2>
        <p className="mb-3 text-xs text-muted">กรอบสีแดง = ความเสียหายที่เกิดขึ้นใหม่ · ภาพมุมอื่นแสดงด้านล่างเพื่อความโปร่งใส</p>
        <CarDiagram diagram={d.diagram} mode="return" className="mb-4 rounded-xl bg-slate-50 p-3"
          onPick={(a) => document.getElementById(`angle-${a}`)?.scrollIntoView({ behavior: "smooth", block: "center" })} />
        <div className="space-y-4">
          {d.angles.map((a: any) => {
            const pre = d.images.pre[a.code], al = d.images.aligned[a.code];
            if (!al) return null;
            const cs = d.comparisons.filter((c: any) => c.angle === a.code && c.is_new_damage && c.post_detection && c.assessment?.status !== "rejected");
            if (!cs.length) return null;
            return (
              <div key={a.code} id={`angle-${a.code}`}>
                <div className="mb-1 flex justify-between text-sm"><b>{a.label}</b>{cs.length ? <span className="text-rose-600">ใหม่ {cs.length} จุด</span> : <span className="text-emerald-600">ไม่พบความผิดปกติ</span>}</div>
                <div className="grid grid-cols-2 gap-2">
                  {pre && <BoxImage url={pre.url} width={pre.width} height={pre.height} boxes={[]} />}
                  <BoxImage url={al.url} width={al.width} height={al.height}
                    boxes={cs.map((c: any) => ({ bbox: c.post_detection.bbox, label: `#${comps.findIndex((x) => x.comparison_id === c.comparison_id) + 1} ${c.damage_label}` }))} />
                </div>
              </div>
            );
          })}
        </div>
        <div className="mt-4 text-xs font-semibold text-emerald-700">มุมอื่นที่ไม่พบความผิดปกติ</div>
        <div className="mt-1 grid grid-cols-4 gap-1">
          {d.angles.filter((a: any) => d.images.aligned[a.code] && !comps.some((c) => c.angle === a.code)).map((a: any) => (
            <div key={a.code}><BoxImage url={d.images.aligned[a.code].url} boxes={[]} className="rounded-md" />
              <div className="text-[10px] text-muted">{a.label}</div></div>
          ))}
        </div>
      </section>
      <section className="card p-4">
        <h2 className="mb-2 font-semibold">รายละเอียดความเสียหายที่เกิดขึ้นใหม่</h2>
        {!comps.length && <div className="text-sm text-emerald-700">ไม่พบความเสียหายใหม่ ขอบคุณที่ดูแลรถเป็นอย่างดี</div>}
        <ul className="divide-y">
          {comps.map((c, i) => (
            <li key={c.comparison_id} className="flex items-start justify-between gap-3 py-2 text-sm">
              <span className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-rose-600 text-xs font-bold text-white">{i + 1}</span>
              <div className="flex-1">
                <div className="font-semibold">{c.damage_label} · {label(c.angle)}</div>
                <div className="text-xs text-muted">{c.description}</div>
                <span className={`mt-1 inline-block rounded px-1.5 text-xs ${SEV_CLS[c.severity]}`}>{c.severity_label}</span>
              </div>
              <div className="text-right font-semibold">{baht(c.assessment?.adjusted_cost ?? c.assessment?.estimated_cost)}</div>
            </li>
          ))}
        </ul>
      </section>
      {d.liability && (
        <section className="card p-4">
          <h2 className="mb-2 font-semibold">สรุปค่าใช้จ่ายและความคุ้มครอง</h2>
          <ol className="list-decimal space-y-1 pl-5 text-sm">{d.liability.steps.map((s: string) => <li key={s}>{s}</li>)}</ol>
          <div className="mt-3 flex items-end justify-between rounded-xl bg-rose-50 p-3">
            <span className="text-sm">ยอดที่คุณต้องรับผิดชอบ</span>
            <span className="text-2xl font-bold text-rose-600">{baht(d.reports.return.customer_liability)}</span>
          </div>
        </section>
      )}
    </>
  );
}

function SignBlock({ title, text, report, token, onDone, disabledReason }: {
  title: string; text: string; report: any; token: string; onDone: (x: any) => void; disabledReason?: string;
}) {
  const [sig, setSig] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [accept, setAccept] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (report.signature) {
    return (
      <section className="card space-y-2 p-4">
        <div className="flex items-center justify-between"><h2 className="font-semibold text-brand-700">{title}</h2><Badge status="signed" /></div>
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={report.signature.signature_data} alt="" className="h-20 rounded border bg-white" />
        <div className="text-xs text-muted">{report.signature.signer_name} · {dt(report.signature.signed_at)}</div>
        <a href={report.pdf_url} target="_blank" className="btn-primary w-full"><Icon name="doc" className="h-4 w-4" />ดาวน์โหลดรายงาน PDF</a>
      </section>
    );
  }
  const submit = async () => {
    setBusy(true); setErr(null);
    try {
      onDone(await api(`/api/public/${token}/sign`, { method: "POST", auth: false,
        json: { report_type: report.report_type, signer_name: name, signature_data: sig, accept } }));
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  return (
    <section className="card space-y-3 p-4">
      <h2 className="font-semibold text-brand-700">{title}</h2>
      <ErrorBox error={err || disabledReason} />
      <a href={report.pdf_url} target="_blank" className="text-sm text-brand-600 underline">ดูรายงานฉบับเต็ม (PDF)</a>
      <div><label className="label">ชื่อผู้ลงนาม</label><input className="input" value={name} onChange={(e) => setName(e.target.value)} /></div>
      <SignaturePad onChange={setSig} />
      <label className="flex gap-2 text-sm"><input type="checkbox" checked={accept} onChange={(e) => setAccept(e.target.checked)} />{text}</label>
      <button className="btn-primary w-full" disabled={busy || !sig || !name || !accept || !!disabledReason} onClick={submit}>
        {busy ? "กำลังบันทึก…" : "ลงนามและยืนยัน"}
      </button>
    </section>
  );
}
