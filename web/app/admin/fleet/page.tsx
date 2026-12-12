"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { api, baht, dt } from "@/lib/api";
import { Badge, ErrorBox, PageHead, Shell, Stat } from "@/components/ui";

export default function Fleet() {
  const [tab, setTab] = useState<"vehicles" | "rentals">("vehicles");
  const [vs, setVs] = useState<any[]>([]);
  const [rs, setRs] = useState<any[]>([]);
  const [cov, setCov] = useState<any[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [q, setQ] = useState("");

  const load = useCallback(async () => {
    try {
      const [a, b, c] = await Promise.all([api("/api/vehicles"), api("/api/rentals"), api("/api/coverage")]);
      setVs(a); setRs(b); setCov(c);
    } catch (e: any) { setErr(e.message); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const today = new Date().toDateString();
  return (
    <Shell role="admin">
      <PageHead title="รถและสัญญาเช่า" sub="จัดการทะเบียนรถ ภาพอ้างอิง และสัญญาเช่าของลูกค้า" actions={<Link href="/admin/calendar" className="btn-ghost">มุมมองปฏิทิน</Link>} />
      <ErrorBox error={err} />
      <div className="mb-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="รถทั้งหมด" value={vs.length} icon="car" sub={`ว่าง ${vs.filter((v) => v.status === "available").length} · เช่า ${vs.filter((v) => v.status === "rented").length}`} />
        <Stat label="สัญญาที่ดำเนินการ" value={rs.filter((r) => r.status !== "closed").length} icon="tag" />
        <Stat label="ครบกำหนดคืนวันนี้" value={rs.filter((r) => r.status === "picked_up" && new Date(r.end_date).toDateString() === today).length} tone="amber" icon="clock" />
        <Stat label="ภาพอ้างอิงครบ 8 มุม" value={`${vs.filter((v) => v.reference_images >= 8).length}/${vs.length}`} tone="green" icon="camera" />
      </div>
      <div className="mb-3 flex flex-wrap gap-2">
        <div className="seg">
          {(["vehicles", "rentals"] as const).map((t) => (
            <button key={t} data-on={tab === t ? "1" : "0"} onClick={() => setTab(t)}>{t === "vehicles" ? "ข้อมูลรถ" : "สัญญาการเช่า"}</button>
          ))}
        </div>
        <input className="input max-w-xs rounded-full" placeholder="ค้นหา" value={q} onChange={(e) => setQ(e.target.value)} />
      </div>
      {tab === "vehicles" ? <Vehicles vs={vs.filter((v) => !q || JSON.stringify(v).includes(q))} reload={load} setErr={setErr} />
        : <Rentals rs={rs.filter((r) => !q || JSON.stringify(r).includes(q))} vs={vs} cov={cov} reload={load} setErr={setErr} />}
    </Shell>
  );
}

function Vehicles({ vs, reload, setErr }: any) {
  const blank = { license_plate: "", brand: "", model: "", year: new Date().getFullYear(), color: "", status: "available", daily_price: 0 };
  const [f, setF] = useState<any>(blank);
  const [edit, setEdit] = useState<number | null>(null);
  const save = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await api(edit ? `/api/vehicles/${edit}` : "/api/vehicles", { method: edit ? "PUT" : "POST", json: { ...f, year: +f.year, daily_price: +f.daily_price } });
      setF(blank); setEdit(null); reload();
    } catch (e: any) { setErr(e.message); }
  };
  const remove = async (v: any) => {
    if (!window.confirm(`ลบรถ ${v.license_plate}?`)) return;
    try { await api(`/api/vehicles/${v.vehicle_id}`, { method: "DELETE" }); reload(); } catch (e: any) { setErr(e.message); }
  };
  return (
    <div className="grid gap-4 lg:grid-cols-3">
      <div className="card overflow-x-auto lg:col-span-2">
        <table className="w-full min-w-[680px]">
          <thead><tr>{["ทะเบียน", "รถ", "ปี/สี", "ราคา/วัน", "สถานะ", "ภาพอ้างอิง", "เช่าแล้ว", ""].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
          <tbody>{vs.map((v: any) => (
            <tr key={v.vehicle_id}>
              <td className="td font-semibold">{v.license_plate}</td><td className="td">{v.brand} {v.model}</td>
              <td className="td">{v.year} · {v.color}</td><td className="td">{baht(v.daily_price)}</td>
              <td className="td"><Badge status={v.status} /></td>
              <td className="td">{v.reference_images}/8</td><td className="td">{v.rental_count}</td>
              <td className="td whitespace-nowrap text-sm"><button className="text-brand-600" onClick={() => { setEdit(v.vehicle_id); setF(v); }}>แก้ไข</button>
                {v.rental_count === 0 && <>{" · "}<button className="text-rose-600" onClick={() => remove(v)}>ลบ</button></>}</td>
            </tr>))}</tbody>
        </table>
      </div>
      <form onSubmit={save} className="card space-y-2 p-4">
        <h2 className="font-semibold">{edit ? "แก้ไขรถ" : "เพิ่มรถ"}</h2>
        {[["license_plate", "ทะเบียน"], ["brand", "ยี่ห้อ"], ["model", "รุ่น"], ["year", "ปี (ค.ศ.)"], ["color", "สี"]].map(([k, l]) => (
          <div key={k}><label className="label">{l}</label><input className="input" required={k !== "color"} value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} /></div>
        ))}
        <div><label className="label">ราคาเช่า/วัน (บาท)</label><input type="number" min={0} className="input" value={f.daily_price} onChange={(e) => setF({ ...f, daily_price: e.target.value })} /></div>
        <div><label className="label">สถานะ</label>
          <select className="input" value={f.status} onChange={(e) => setF({ ...f, status: e.target.value })}>
            <option value="available">พร้อมให้เช่า</option><option value="rented">ถูกเช่า</option><option value="maintenance">ซ่อมบำรุง</option>
          </select></div>
        <div className="flex gap-2"><button className="btn-primary flex-1">บันทึก</button>{edit && <button type="button" className="btn-ghost" onClick={() => { setEdit(null); setF(blank); }}>ยกเลิก</button>}</div>
      </form>
    </div>
  );
}

const ACTIVE_STATUSES = ["booked", "pre_inspected", "picked_up", "post_inspected"];

function Rentals({ rs, vs, cov, reload, setErr }: any) {
  const pad = (d: Date) => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
  const [f, setF] = useState<any>({ vehicle_id: "", name: "", phone: "", email: "", id_card: "", driver_license: "",
    start_date: pad(new Date()), end_date: pad(new Date(Date.now() + 2 * 86400000)), total_price: 0, coverage_id: "" });

  const days = Math.max(1, Math.ceil((new Date(f.end_date).getTime() - new Date(f.start_date).getTime()) / 86400000));
  const freeVehicles = vs.filter((v: any) => {
    if (v.status === "maintenance") return false;
    const s = new Date(f.start_date).getTime(), e = new Date(f.end_date).getTime();
    return !rs.some((r: any) => r.vehicle.vehicle_id === v.vehicle_id && ACTIVE_STATUSES.includes(r.status) &&
      new Date(r.start_date).getTime() < e && new Date(r.end_date).getTime() > s);
  });
  const pickVehicle = (vid: string) => {
    const v = vs.find((x: any) => String(x.vehicle_id) === vid);
    setF({ ...f, vehicle_id: vid, total_price: v ? v.daily_price * days : f.total_price });
  };

  const save = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await api("/api/rentals", { method: "POST", json: {
        vehicle_id: +f.vehicle_id, coverage_id: f.coverage_id ? +f.coverage_id : null, start_date: f.start_date, end_date: f.end_date,
        total_price: +f.total_price, customer: { name: f.name, phone: f.phone, email: f.email, id_card: f.id_card, driver_license: f.driver_license } } });
      reload();
    } catch (e: any) { setErr(e.message); }
  };
  const remove = async (r: any) => {
    if (!window.confirm(`ลบสัญญา #${r.rental_id} (${r.vehicle.license_plate} · ${r.customer.name})? ภาพที่ถ่ายไว้จะถูกลบด้วย`)) return;
    try { await api(`/api/rentals/${r.rental_id}`, { method: "DELETE" }); reload(); } catch (e: any) { setErr(e.message); }
  };
  return (
    <div className="grid gap-4 lg:grid-cols-3">
      <div className="card overflow-x-auto lg:col-span-2">
        <table className="w-full min-w-[720px]">
          <thead><tr>{["สัญญา", "รถ", "ผู้เช่า", "ช่วงเช่า", "ความคุ้มครอง", "สถานะ", ""].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
          <tbody>{rs.map((r: any) => (
            <tr key={r.rental_id}>
              <td className="td">#{r.rental_id}<div className="text-xs text-slate-400">{baht(r.total_price)}</div></td>
              <td className="td">{r.vehicle.license_plate}</td>
              <td className="td">{r.customer.name}<div className="text-xs text-slate-400">{r.customer.phone}</div></td>
              <td className="td text-xs">{dt(r.start_date)}<br />{dt(r.end_date)}</td>
              <td className="td text-xs">{r.coverage?.name ?? "-"}</td>
              <td className="td"><Badge status={r.status} /></td>
              <td className="td text-xs"><Link className="text-brand-600" href={`/staff/rentals/${r.rental_id}/${r.status === "post_inspected" || r.status === "closed" ? "review" : "capture/pre"}`}>เปิด</Link>
                {" · "}<a className="text-brand-600" href={r.customer_link} target="_blank">ลิงก์ลูกค้า</a>
                {(r.status === "booked" || r.status === "pre_inspected") && <>{" · "}<button className="text-rose-600" onClick={() => remove(r)}>ลบ</button></>}</td>
            </tr>))}</tbody>
        </table>
      </div>
      <form onSubmit={save} className="card space-y-2 p-4">
        <h2 className="font-semibold">สร้างสัญญาเช่า</h2>
        <div><label className="label">รถ</label>
          <select className="input" required value={f.vehicle_id} onChange={(e) => pickVehicle(e.target.value)}>
            <option value="">เลือกรถ ({freeVehicles.length} คันว่างในช่วงนี้)</option>
            {freeVehicles.map((v: any) => <option key={v.vehicle_id} value={v.vehicle_id}>{v.license_plate} · {v.brand} {v.model} · {baht(v.daily_price)}/วัน</option>)}
          </select></div>
        {[["name", "ชื่อผู้เช่า"], ["phone", "เบอร์โทร"], ["email", "อีเมล"], ["id_card", "เลขบัตรประชาชน"], ["driver_license", "เลขใบขับขี่"]].map(([k, l]) => (
          <div key={k}><label className="label">{l}</label><input className="input" required={k === "name" || k === "phone"} value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} /></div>
        ))}
        <div className="grid grid-cols-2 gap-2">
          <div><label className="label">รับรถ</label><input type="datetime-local" className="input" value={f.start_date} onChange={(e) => setF({ ...f, start_date: e.target.value })} /></div>
          <div><label className="label">คืนรถ</label><input type="datetime-local" className="input" value={f.end_date} onChange={(e) => setF({ ...f, end_date: e.target.value })} /></div>
        </div>
        <div className="grid grid-cols-2 gap-2">
          <div><label className="label">ค่าเช่ารวม (บาท)</label><input type="number" className="input" value={f.total_price} onChange={(e) => setF({ ...f, total_price: e.target.value })} /></div>
          <div><label className="label">ความคุ้มครอง</label>
            <select className="input" value={f.coverage_id} onChange={(e) => setF({ ...f, coverage_id: e.target.value })}>
              <option value="">ให้ลูกค้าเลือกเอง</option>{cov.map((c: any) => <option key={c.coverage_id} value={c.coverage_id}>{c.name}</option>)}
            </select></div>
        </div>
        <button className="btn-primary w-full">สร้างสัญญา</button>
      </form>
    </div>
  );
}
