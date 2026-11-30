"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { api, baht, dt } from "@/lib/api";
import CustomerLink from "@/components/CustomerLink";
import { Badge, ErrorBox, Loading, Shell } from "@/components/ui";

/** หลังตรวจก่อนเช่า: ส่งลิงก์ให้ลูกค้า เลือกซื้อความคุ้มครอง และเซ็นรับรถ */
export default function Handover() {
  const { id } = useParams<{ id: string }>();
  const [r, setR] = useState<any>(null);
  const [cov, setCov] = useState<any[]>([]);
  const [err, setErr] = useState<string | null>(null);

  const load = useCallback(() => {
    api(`/api/rentals/${id}`).then(setR).catch((e) => setErr(e.message));
  }, [id]);
  useEffect(() => { load(); api("/api/coverage").then(setCov); const t = setInterval(load, 5000); return () => clearInterval(t); }, [load]);

  const choose = async (cid: number | null) => {
    try { setR(await api(`/api/rentals/${id}/coverage`, { method: "POST", json: { coverage_id: cid } })); } catch (e: any) { setErr(e.message); }
  };

  if (!r) return <Shell><ErrorBox error={err} /><Loading /></Shell>;
  const pickup = r.reports.pickup;
  const signed = !!pickup?.signature;
  const days = Math.max(1, Math.round((new Date(r.end_date).getTime() - new Date(r.start_date).getTime()) / 86400000));

  return (
    <Shell>
      <Link href="/staff" className="text-sm text-brand-600">← กลับหน้างาน</Link>
      <h1 className="h-page mb-4">ส่งมอบรถ · {r.vehicle.license_plate}</h1>
      <ErrorBox error={err} />
      <div className="grid gap-4 md:grid-cols-3">
        <div className="card p-4"><h2 className="mb-3 font-semibold text-brand-700">1. ลิงก์ลูกค้า</h2><CustomerLink url={r.customer_link} /></div>
        <div className="card p-4">
          <h2 className="mb-1 font-semibold">2. ความคุ้มครอง (ลูกค้าเลือก)</h2>
          <p className="mb-3 text-xs text-muted">ลูกค้าเลือกเองผ่านลิงก์ หรือพนักงานบันทึกแทนที่เคาน์เตอร์</p>
          <div className="space-y-2">
            {cov.filter((c) => c.is_active).map((c) => {
              const sel = r.coverage?.coverage_id === c.coverage_id;
              return (
                <button key={c.coverage_id} disabled={signed} onClick={() => choose(c.coverage_id)}
                  className={`w-full rounded-xl border p-3 text-left text-sm ${sel ? "border-brand-500 bg-brand-50" : "border-slate-200"}`}>
                  <div className="flex justify-between font-semibold"><span>{c.name}</span><span>{c.daily_price ? `${baht(c.daily_price * days)}` : "ฟรี"}</span></div>
                  <div className="text-xs text-muted">{c.type !== "none" ? `Excess ${baht(c.excess)} · ` : ""}{c.description}</div>
                </button>
              );
            })}
          </div>
          <div className="mt-2 text-xs">{r.insurance_decided_at ? `บันทึกเมื่อ ${dt(r.insurance_decided_at)}` : <span className="text-amber-600">ยังไม่ได้เลือก</span>}</div>
        </div>
        <div className="card p-4">
          <h2 className="mb-3 font-semibold text-brand-700">3. ลูกค้าเซ็นรับรถ</h2>
          {pickup ? <Badge status={pickup.status} /> : <span className="text-sm text-slate-400">ยังไม่ได้ยืนยันผลตรวจ</span>}
          {signed && (
            <div className="mt-3 space-y-2 text-sm">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={pickup.signature.signature_data} alt="sig" className="h-20 rounded border bg-white" />
              <div>{pickup.signature.signer_name} · {dt(pickup.signature.signed_at)}</div>
              <a className="btn-ghost w-full" href={pickup.pdf_url} target="_blank">เปิดรายงาน PDF</a>
              <div className="rounded-xl bg-emerald-50 p-3 text-emerald-700">ส่งมอบรถเรียบร้อย ✓</div>
            </div>
          )}
          {!signed && <p className="mt-3 text-xs text-muted">หน้านี้อัปเดตอัตโนมัติเมื่อลูกค้าเซ็น</p>}
          <Link href={`/staff/rentals/${id}/capture/pre`} className="btn-ghost mt-3 w-full">แก้ไขภาพก่อนเช่า</Link>
        </div>
      </div>
    </Shell>
  );
}
