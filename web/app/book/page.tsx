"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { api, baht, dt } from "@/lib/api";
import { ErrorBox } from "@/components/ui";
import { Icon, Logo } from "@/components/icons";

const pad = (d: Date) => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
const STEPS = ["เลือกวันที่", "เลือกรถ", "ข้อมูลผู้เช่า", "เสร็จสิ้น"];

/** หน้าจองรถออนไลน์สำหรับลูกค้า (ไม่ต้องมีบัญชี) — ไม่มีการจองที่สมบูรณ์ ระบบตรวจสภาพรถก็เริ่มงานไม่ได้ */
export default function BookPage() {
  const [step, setStep] = useState(1);
  const [range, setRange] = useState({
    start_date: pad(new Date(Date.now() + 2 * 3600000)),
    end_date: pad(new Date(Date.now() + 3 * 86400000)),
  });
  const [vehicles, setVehicles] = useState<any[] | null>(null);
  const [vehicle, setVehicle] = useState<any>(null);
  const [customer, setCustomer] = useState<any>({ name: "", phone: "", email: "", id_card: "", driver_license: "" });
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<any>(null);

  const days = Math.max(1, Math.ceil((new Date(range.end_date).getTime() - new Date(range.start_date).getTime()) / 86400000));

  const searchVehicles = async (e: FormEvent) => {
    e.preventDefault();
    setErr(null);
    if (new Date(range.end_date) <= new Date(range.start_date)) { setErr("วันคืนรถต้องหลังวันรับรถ"); return; }
    setBusy(true);
    try {
      const qs = new URLSearchParams({ start_date: range.start_date, end_date: range.end_date }).toString();
      const vs = await api(`/api/public/vehicles?${qs}`, { auth: false });
      setVehicles(vs);
      setStep(2);
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };

  const pick = (v: any) => { setVehicle(v); setErr(null); setStep(3); };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setErr(null);
    setBusy(true);
    try {
      const r = await api("/api/public/bookings", { method: "POST", auth: false,
        json: { vehicle_id: vehicle.vehicle_id, start_date: range.start_date, end_date: range.end_date, customer } });
      setResult(r);
      setStep(4);
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };

  return (
    <div className="page-bg min-h-screen">
      <header className="mx-auto flex max-w-4xl items-center justify-between gap-2.5 px-6 py-5">
        <Link href="/book" className="flex items-center gap-2.5"><Logo /><span className="font-bold text-brand-700">VRIS · AI Inspection</span></Link>
        <Link href="/login" className="text-sm text-muted hover:text-brand-700">เจ้าหน้าที่เข้าสู่ระบบ</Link>
      </header>

      <main className="mx-auto max-w-4xl px-6 pb-16">
        <span className="eyebrow"><span className="h-1.5 w-1.5 rounded-full bg-ok" />จองรถออนไลน์</span>
        <h1 className="mt-3 text-3xl font-bold tracking-tight text-brand-700 sm:text-4xl">จองรถเช่าล่วงหน้า</h1>
        <p className="mt-2 max-w-lg text-[15px] leading-relaxed text-muted">
          เลือกวันรับ–คืนรถ เลือกรถที่ว่างในช่วงเวลานั้น กรอกข้อมูลผู้เช่า แล้วรับลิงก์ติดตามสถานะ
          เพื่อเลือกซื้อความคุ้มครองและเซ็นรับรถทันทีที่เจ้าหน้าที่ตรวจสภาพรถเสร็จ
        </p>

        <StepBar step={step} />
        <div className="mt-4"><ErrorBox error={err} /></div>

        {step === 1 && (
          <form onSubmit={searchVehicles} className="card shadow-glow mt-4 max-w-md space-y-4 p-6">
            <div>
              <label className="label">วันรับรถ</label>
              <input type="datetime-local" required className="input" value={range.start_date}
                onChange={(e) => setRange({ ...range, start_date: e.target.value })} />
            </div>
            <div>
              <label className="label">วันคืนรถ</label>
              <input type="datetime-local" required className="input" value={range.end_date}
                onChange={(e) => setRange({ ...range, end_date: e.target.value })} />
            </div>
            <div className="text-xs text-muted">ระยะเวลาเช่า {days} วัน</div>
            <button className="btn-primary w-full py-3" disabled={busy}>{busy ? "กำลังค้นหา…" : "ค้นหารถที่ว่าง"}</button>
          </form>
        )}

        {step === 2 && (
          <div className="mt-4">
            <button className="btn-ghost mb-3" onClick={() => setStep(1)}><Icon name="chevron" className="h-4 w-4 rotate-180" />แก้ไขวันที่</button>
            {!vehicles?.length ? (
              <div className="card p-8 text-center text-slate-400">ไม่มีรถว่างในช่วงเวลานี้ ลองเปลี่ยนวันที่</div>
            ) : (
              <div className="grid gap-3 sm:grid-cols-2">
                {vehicles.map((v) => (
                  <button key={v.vehicle_id} onClick={() => pick(v)} className="card card-hover flex flex-col gap-3 p-4 text-left">
                    <div className="flex items-center gap-3">
                      <div className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-600"><Icon name="car" /></div>
                      <div>
                        <div className="font-bold text-brand-700">{v.brand} {v.model}</div>
                        <div className="text-xs text-muted">{v.license_plate} · สี{v.color} · {v.year}</div>
                      </div>
                    </div>
                    <div className="flex items-end justify-between border-t border-line pt-2">
                      <span className="text-xs text-muted">รวม {days} วัน</span>
                      <span className="text-lg font-bold text-brand-700">{baht(v.daily_price * days)}</span>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>
        )}

        {step === 3 && vehicle && (
          <form onSubmit={submit} className="card shadow-glow mt-4 max-w-md space-y-4 p-6">
            <button type="button" className="text-xs font-semibold text-brand-600" onClick={() => setStep(2)}>&larr; เลือกรถคันอื่น</button>
            <div className="rounded-xl bg-brand-50 p-3 text-sm">
              <div className="font-semibold text-brand-700">{vehicle.brand} {vehicle.model} · {vehicle.license_plate}</div>
              <div className="mt-1 text-xs text-muted">{dt(range.start_date)} – {dt(range.end_date)} ({days} วัน)</div>
              <div className="mt-1 font-bold text-brand-700">{baht(vehicle.daily_price * days)}</div>
            </div>
            <h2 className="font-semibold">ข้อมูลผู้เช่า</h2>
            {[["name", "ชื่อ-นามสกุล"], ["phone", "เบอร์โทร"], ["email", "อีเมล"], ["id_card", "เลขบัตรประชาชน"], ["driver_license", "เลขใบขับขี่"]].map(([k, l]) => (
              <div key={k}>
                <label className="label">{l}</label>
                <input className="input" required={k === "name" || k === "phone"} value={customer[k]}
                  onChange={(e) => setCustomer({ ...customer, [k]: e.target.value })} />
              </div>
            ))}
            <button className="btn-primary w-full py-3" disabled={busy}>{busy ? "กำลังบันทึก…" : "ยืนยันการจอง"}</button>
          </form>
        )}

        {step === 4 && result && (
          <div className="card shadow-glow mt-4 max-w-md space-y-3 p-6 text-center">
            <div className="mx-auto grid h-14 w-14 place-items-center rounded-full bg-emerald-50 text-emerald-600"><Icon name="check" className="h-7 w-7" /></div>
            <h2 className="text-lg font-bold text-brand-700">จองรถสำเร็จ</h2>
            <p className="text-sm text-muted">สัญญา #{result.rental_id} · {result.vehicle.brand} {result.vehicle.model} ({result.vehicle.license_plate})</p>
            <p className="text-xs text-muted">บันทึกลิงก์นี้ไว้เพื่อติดตามสถานะการจอง เลือกซื้อความคุ้มครอง และเซ็นรับรถเมื่อเจ้าหน้าที่ตรวจสภาพรถเสร็จ</p>
            <a href={result.customer_link} className="btn-primary block w-full py-3">เปิดหน้าติดตามการจอง</a>
          </div>
        )}
      </main>
    </div>
  );
}

function StepBar({ step }: { step: number }) {
  return (
    <div className="mt-6 flex flex-wrap items-center gap-2 text-xs">
      {STEPS.map((l, i) => (
        <div key={l} className="flex items-center gap-2">
          <span className={`grid h-6 w-6 place-items-center rounded-full font-semibold ${i + 1 <= step ? "bg-brand-600 text-white" : "bg-slate-200 text-slate-500"}`}>{i + 1}</span>
          <span className={i + 1 === step ? "font-semibold text-brand-700" : "text-muted"}>{l}</span>
          {i < STEPS.length - 1 && <span className="mx-1 h-px w-6 bg-slate-200" />}
        </div>
      ))}
    </div>
  );
}
