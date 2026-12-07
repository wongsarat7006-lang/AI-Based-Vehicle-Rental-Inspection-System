"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, baht, dt } from "@/lib/api";
import { Badge, ErrorBox, Loading, PageHead, Shell, Stat } from "@/components/ui";
import { Icon } from "@/components/icons";

const LEVEL: Record<string, string> = { high: "border-rose-300 bg-rose-50", medium: "border-amber-300 bg-amber-50", low: "border-slate-200 bg-slate-50" };

export default function AdminDashboard() {
  const [s, setS] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => { api("/api/admin/stats").then(setS).catch((e) => setErr(e.message)); }, []);

  return (
    <Shell role="admin">
      <PageHead title="ภาพรวมการตรวจสภาพ" sub="สรุปงานตรวจสภาพ ความเสียหาย และประสิทธิภาพของ AI" actions={<Link href="/admin/calendar" className="btn-ghost">ดูปฏิทินการเช่า</Link>} />
      <ErrorBox error={err} />
      {!s ? <Loading /> : (
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat label="การตรวจสภาพเดือนนี้" value={s.inspections.total} icon="scan"
              sub={`ก่อนเช่า ${s.inspections.pre} · คืนรถ ${s.inspections.post} · เดือนก่อน ${s.inspections.prev_total}`} />
            <Stat label="จุดความเสียหายใหม่" value={s.new_damages} tone="rose" icon="alert" sub={`AI ต้องแก้ไข ${(s.model.correction_rate * 100).toFixed(0)}%`} />
            <Stat label="ค่าเสียหายรวม" value={baht(s.cost.total)} tone="amber" icon="tag" sub={`ลูกค้าจ่าย ${baht(s.cost.customer)} · ประกันรับ ${baht(s.cost.covered)}`} />
            <Stat label="รอดำเนินการ" value={s.pending} tone="green" icon="clock" sub={`รถว่าง ${s.fleet.available} · ถูกเช่า ${s.fleet.rented}`} />
          </div>

          <div className="grid gap-4 lg:grid-cols-3">
            <div className="card card-hover p-6 lg:col-span-2">
              <h2 className="mb-4 font-semibold text-brand-700">สถิติความเสียหายแยกตามประเภท</h2>
              <DamageBars data={s.damage_by_type} />
            </div>
            <div className="card-navy p-6">
              <div className="relative z-10">
                <div className="mb-1 inline-flex items-center gap-1.5 rounded-full bg-white/10 px-2.5 py-1 text-[11px]"><Icon name="sparkle" className="h-3 w-3 text-lime-400" />YOLOv8 · CarDD</div>
                <h2 className="mb-4 text-lg font-semibold">ประสิทธิภาพโมเดล AI</h2>
                <dl className="space-y-2.5 text-sm [&_dt]:text-white/70">
                  <Row k="โหมด" v={s.model.mode === "demo" ? <span className="text-amber-300">DEMO (ยังไม่มี best.pt)</span> : `YOLOv8 · ${s.model.path}`} />
                  <Row k="ตรวจจับทั้งหมด" v={`${s.model.ai_detections} จุด`} />
                  <Row k="ค่าความมั่นใจเฉลี่ย" v={s.model.avg_confidence != null ? `${(s.model.avg_confidence * 100).toFixed(1)}%` : "-"} />
                  <Row k="พนักงานปฏิเสธผล" v={s.model.rejected} />
                  <Row k="พนักงานเพิ่มเอง" v={s.model.manual_added} />
                  <Row k="อัตราการแก้ไข" v={`${(s.model.correction_rate * 100).toFixed(1)}%`} />
                </dl>
              </div>
            </div>
          </div>

          <div className="grid gap-4 lg:grid-cols-3">
            <div className="card p-4">
              <h2 className="mb-3 flex items-center gap-1.5 font-semibold text-brand-700"><Icon name="alert" className="h-4 w-4 text-amber-500" />แจ้งเตือนด่วน</h2>
              <div className="space-y-2">
                {s.alerts.map((a: any, i: number) => (
                  <div key={i} className={`rounded-xl border p-3 text-sm transition hover:shadow-sm ${LEVEL[a.level]}`}>
                    {a.message}
                    <div className="mt-1 flex gap-3 text-xs">
                      {a.phone && <a href={`tel:${a.phone}`} className="text-brand-600">โทร {a.phone}</a>}
                      <Link href={`/staff/rentals/${a.rental_id}/review`} className="text-brand-600">เปิดรายการ</Link>
                    </div>
                  </div>
                ))}
                {!s.alerts.length && <div className="text-sm text-slate-400">ไม่มีรายการเร่งด่วน</div>}
              </div>
            </div>
            <div className="card overflow-x-auto p-4 lg:col-span-2">
              <h2 className="mb-3 font-semibold text-brand-700">รายการตรวจสภาพล่าสุด</h2>
              <table className="w-full min-w-[640px]">
                <thead><tr>{["รายงาน", "รถ", "ผู้เช่า", "ประเภท", "เวลา", "ลูกค้าจ่าย", "สถานะ"].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
                <tbody>
                  {s.recent.map((r: any) => (
                    <tr key={r.report_id}>
                      <td className="td">R-{String(r.report_id).padStart(5, "0")}</td>
                      <td className="td">{r.license_plate}<div className="text-xs text-slate-400">{r.vehicle}</div></td>
                      <td className="td">{r.customer}</td>
                      <td className="td">{r.report_type === "return" ? "คืนรถ" : "รับรถ"}</td>
                      <td className="td text-xs">{dt(r.created_at)}</td>
                      <td className="td">{r.report_type === "return" ? baht(r.customer_liability) : "-"}</td>
                      <td className="td"><Badge status={r.status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </Shell>
  );
}

function Row({ k, v }: { k: string; v: React.ReactNode }) {
  return <div className="flex justify-between gap-2"><dt className="text-muted">{k}</dt><dd className="text-right font-semibold">{v}</dd></div>;
}

function DamageBars({ data }: { data: any[] }) {
  const max = Math.max(1, ...data.map((d) => d.count));
  const total = data.reduce((n, d) => n + d.count, 0);
  return (
    <div className="space-y-3">
      {data.map((d) => (
        <div key={d.damage_type} className="grid grid-cols-[110px_1fr_150px] items-center gap-3 text-sm">
          <span>{d.label}</span>
          <div className="h-6 rounded-full bg-brand-50">
            <div className="flex h-6 items-center justify-end rounded-full pr-2 text-xs font-semibold text-white transition-all duration-500 ease-snap"
              style={{ width: `${Math.max(d.count ? 8 : 0, (d.count / max) * 100)}%`, background: "linear-gradient(90deg, #3355c9, #1c398e)" }}>{d.count || ""}</div>
          </div>
          <span className="text-xs text-muted">{total ? ((d.count / total) * 100).toFixed(0) : 0}% · เฉลี่ย {baht(d.avg_cost)}/จุด</span>
        </div>
      ))}
    </div>
  );
}
