"use client";

import { useCallback, useEffect, useState } from "react";
import { api, baht, SEV_CLS } from "@/lib/api";
import { ErrorBox, PageHead, Shell } from "@/components/ui";

const TYPES: Record<string, string> = { scratch: "รอยขีดข่วน", dent: "รอยบุบ", crack: "รอยแตกร้าว", glass_shatter: "กระจกแตก", lamp_broken: "ไฟแตก" };
const SEV = ["minor", "moderate", "severe"];
const SEV_L: Record<string, string> = { minor: "เล็กน้อย", moderate: "ปานกลาง", severe: "รุนแรง" };
const SIZE_RULE: Record<string, string> = {
  scratch: "ยาว <100 / 100–300 / >300 มม.", dent: "Ø <50 / 50–150 / >150 มม.", crack: "ยาว <50 / 50–150 / >150 มม.",
  glass_shatter: "Ø <30 / 30–120 / >120 มม.", lamp_broken: "Ø <40 / 40–120 / >120 มม.",
};

export default function Pricing() {
  const [refs, setRefs] = useState<any[]>([]);
  const [cov, setCov] = useState<any[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const load = useCallback(async () => {
    try { setRefs(await api("/api/references")); setCov(await api("/api/coverage")); } catch (e: any) { setErr(e.message); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const saveRef = async (r: any) => {
    setErr(null);
    try {
      const body = { damage_type: r.damage_type, severity: r.severity, description: r.description, price_min: +r.price_min, price_max: +r.price_max };
      await api(r.reference_id ? `/api/references/${r.reference_id}` : "/api/references", { method: r.reference_id ? "PUT" : "POST", json: body });
      setMsg("บันทึกราคาอ้างอิงแล้ว"); load();
    } catch (e: any) { setErr(e.message); }
  };
  const saveCov = async (c: any) => {
    setErr(null);
    try {
      const body = { name: c.name, type: c.type, excess: +c.excess, daily_price: +c.daily_price, description: c.description, is_active: c.is_active };
      await api(c.coverage_id ? `/api/coverage/${c.coverage_id}` : "/api/coverage", { method: c.coverage_id ? "PUT" : "POST", json: body });
      setMsg("บันทึกความคุ้มครองแล้ว"); load();
    } catch (e: any) { setErr(e.message); }
  };

  return (
    <Shell role="admin">
      <PageHead title="ราคาอ้างอิงและความคุ้มครอง" sub="ราคาต่อจุดคำนวณจากขนาดรอยภายในช่วงราคาของระดับความรุนแรง · การแก้ไขไม่กระทบผลประเมินที่ยืนยันไปแล้ว" />
      <ErrorBox error={err} />
      {msg && <div className="mb-3 rounded-xl bg-emerald-50 px-4 py-2 text-sm text-emerald-700">{msg}</div>}
      <div className="grid gap-4 lg:grid-cols-2">
        {Object.entries(TYPES).map(([t, label]) => (
          <div key={t} className="card p-4">
            <div className="mb-2 flex items-center justify-between"><h2 className="font-semibold">{label}</h2><span className="text-xs text-muted">{SIZE_RULE[t]}</span></div>
            <div className="space-y-2">
              {SEV.map((s) => {
                const r = refs.find((x) => x.damage_type === t && x.severity === s) ?? { damage_type: t, severity: s, description: "", price_min: 0, price_max: 0 };
                return <RefRow key={`${t}-${s}-${r.reference_id ?? "new"}-${r.price_min}-${r.price_max}`} r={r} onSave={saveRef} />;
              })}
            </div>
          </div>
        ))}
      </div>

      <h2 className="mb-3 mt-10 text-lg font-bold text-brand-700">แพ็กเกจความคุ้มครอง (ลูกค้าเลือกซื้อตอนรับรถ)</h2>
      <div className="grid gap-4 lg:grid-cols-3">
        {[...cov, { name: "", type: "cdw", excess: 0, daily_price: 0, description: "", is_active: true }].map((c, i) => (
          <CovCard key={`${c.coverage_id ?? "new"}-${i}-${c.excess}-${c.daily_price}`} c={c} onSave={saveCov} />
        ))}
      </div>
    </Shell>
  );
}

function RefRow({ r, onSave }: { r: any; onSave: (r: any) => void }) {
  const [f, setF] = useState(r);
  return (
    <div className="grid grid-cols-[80px_1fr_90px_90px_60px] items-center gap-2">
      <span className={`rounded px-2 py-1 text-center text-xs font-semibold ${SEV_CLS[r.severity]}`}>{SEV_L[r.severity]}</span>
      <input className="input py-1 text-xs" value={f.description} placeholder="คำอธิบาย" onChange={(e) => setF({ ...f, description: e.target.value })} />
      <input className="input py-1" type="number" value={f.price_min} onChange={(e) => setF({ ...f, price_min: e.target.value })} />
      <input className="input py-1" type="number" value={f.price_max} onChange={(e) => setF({ ...f, price_max: e.target.value })} />
      <button className="btn-ghost px-2 py-1" onClick={() => onSave(f)}>บันทึก</button>
    </div>
  );
}

function CovCard({ c, onSave }: { c: any; onSave: (c: any) => void }) {
  const [f, setF] = useState(c);
  return (
    <div className="card space-y-2 p-4">
      <div className="flex items-center justify-between">
        <span className="font-semibold">{c.coverage_id ? c.name : "เพิ่มแพ็กเกจใหม่"}</span>
        {c.coverage_id && <span className="text-xs text-muted">{c.type === "none" ? "ไม่มี Excess" : `Excess ${baht(c.excess)}`}</span>}
      </div>
      <div><label className="label">ชื่อ</label><input className="input" value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} /></div>
      <div className="grid grid-cols-3 gap-2">
        <div><label className="label">ประเภท</label>
          <select className="input" value={f.type} onChange={(e) => setF({ ...f, type: e.target.value })}>
            <option value="none">ไม่มี</option><option value="cdw">CDW</option><option value="scdw">SCDW</option></select></div>
        <div><label className="label">Excess</label><input type="number" className="input" value={f.excess} onChange={(e) => setF({ ...f, excess: e.target.value })} /></div>
        <div><label className="label">ราคา/วัน</label><input type="number" className="input" value={f.daily_price} onChange={(e) => setF({ ...f, daily_price: e.target.value })} /></div>
      </div>
      <div><label className="label">รายละเอียด/เงื่อนไข</label><textarea className="input" rows={2} value={f.description} onChange={(e) => setF({ ...f, description: e.target.value })} /></div>
      <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={f.is_active} onChange={(e) => setF({ ...f, is_active: e.target.checked })} />เปิดให้ลูกค้าเลือก</label>
      <button className="btn-primary w-full" disabled={!f.name} onClick={() => onSave(f)}>บันทึก</button>
    </div>
  );
}
