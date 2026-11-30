"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { api, STATUS } from "@/lib/api";
import { Icon } from "@/components/icons";
import { ErrorBox, Loading, PageHead, Shell } from "@/components/ui";

const DAY = 86400000;
const TH_DOW = ["อา", "จ", "อ", "พ", "พฤ", "ศ", "ส"];
const start0 = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate());

/** ปฏิทินการเช่าแบบ timeline: แถว = รถ, คอลัมน์ = วัน, แถบสี = สัญญาเช่าตามสถานะ */
export default function CalendarPage() {
  const router = useRouter();
  const [vs, setVs] = useState<any[] | null>(null);
  const [rs, setRs] = useState<any[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [span, setSpan] = useState(21);
  const [offset, setOffset] = useState(0);

  useEffect(() => {
    Promise.all([api("/api/vehicles"), api("/api/rentals")]).then(([a, b]) => { setVs(a); setRs(b); }).catch((e) => setErr(e.message));
  }, []);

  const from = useMemo(() => new Date(start0(new Date()).getTime() - 3 * DAY + offset * 7 * DAY), [offset]);
  const days = Array.from({ length: span }, (_, i) => new Date(from.getTime() + i * DAY));
  const today = start0(new Date()).getTime();
  const colW = span > 21 ? 34 : 44;

  const open = (r: any) => {
    const to = r.status === "booked" || r.status === "pre_inspected" ? `capture/pre`
      : r.status === "picked_up" ? `capture/post` : "review";
    router.push(`/staff/rentals/${r.rental_id}/${r.status === "pre_inspected" ? "handover" : to}`);
  };

  const legend = ["booked", "picked_up", "post_inspected", "closed"];

  return (
    <Shell role="admin">
      <PageHead title="ปฏิทินการเช่า" sub="ดูรถทุกคันกับสัญญาเช่าในมุมมองเดียว กดที่แถบเพื่อเปิดงานตรวจสภาพ"
        actions={<Link href="/admin/fleet" className="btn-primary"><Icon name="plus" />สร้างสัญญาเช่า</Link>} />
      <ErrorBox error={err} />
      {!vs ? <Loading /> : (
        <div className="card overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-4 py-3">
            <div className="flex items-center gap-2">
              <button className="btn-ghost px-3 py-1.5" onClick={() => setOffset(offset - 1)} aria-label="ก่อนหน้า"><Icon name="chevron" className="h-4 w-4 rotate-180" /></button>
              <button className="btn-ghost px-4 py-1.5" onClick={() => setOffset(0)}>วันนี้</button>
              <button className="btn-ghost px-3 py-1.5" onClick={() => setOffset(offset + 1)} aria-label="ถัดไป"><Icon name="chevron" className="h-4 w-4" /></button>
              <span className="ml-2 text-sm text-muted">
                {days[0].toLocaleDateString("th-TH", { day: "numeric", month: "short" })} – {days[span - 1].toLocaleDateString("th-TH", { day: "numeric", month: "short", year: "numeric" })}
              </span>
            </div>
            <div className="seg">
              {[[14, "2 สัปดาห์"], [21, "3 สัปดาห์"], [35, "5 สัปดาห์"]].map(([n, l]) => (
                <button key={n} data-on={span === n ? "1" : "0"} onClick={() => setSpan(n as number)}>{l}</button>
              ))}
            </div>
          </div>

          <div className="overflow-x-auto">
            <div style={{ minWidth: 220 + colW * span }}>
              {/* หัวตาราง */}
              <div className="flex border-b border-line bg-slate-50/60 text-[11px] text-muted">
                <div className="sticky left-0 z-10 w-[220px] shrink-0 bg-slate-50 px-4 py-2 font-semibold">รถ</div>
                {days.map((d) => {
                  const isToday = d.getTime() === today;
                  return (
                    <div key={d.getTime()} style={{ width: colW }} className={`shrink-0 py-1.5 text-center ${isToday ? "rounded-md bg-brand-600 font-semibold text-white" : ""}`}>
                      <div>{TH_DOW[d.getDay()]}</div><div className="text-[12px] font-semibold">{d.getDate()}</div>
                    </div>
                  );
                })}
              </div>
              {/* แถวรถ */}
              {vs.map((v) => {
                const mine = rs.filter((r) => r.vehicle.vehicle_id === v.vehicle_id);
                return (
                  <div key={v.vehicle_id} className="relative flex border-b border-slate-100 hover:bg-slate-50/50">
                    <div className="sticky left-0 z-10 w-[220px] shrink-0 bg-white px-4 py-3">
                      <div className="text-sm font-semibold">{v.brand} {v.model}</div>
                      <div className="text-xs text-muted">{v.license_plate}</div>
                    </div>
                    <div className="relative" style={{ width: colW * span, height: 58 }}>
                      {days.map((d, i) => (
                        <div key={i} className={`absolute inset-y-0 border-l ${d.getTime() === today ? "border-brand-400 bg-brand-50/50" : "border-slate-100"} ${[0, 6].includes(d.getDay()) ? "bg-slate-50/60" : ""}`}
                          style={{ left: i * colW, width: colW }} />
                      ))}
                      {mine.map((r) => {
                        const s = new Date(r.start_date).getTime(), e = new Date(r.end_date).getTime();
                        const x0 = ((s - from.getTime()) / DAY) * colW, x1 = ((e - from.getTime()) / DAY) * colW;
                        if (x1 < 0 || x0 > colW * span) return null;
                        const left = Math.max(0, x0), width = Math.max(colW * 0.6, Math.min(colW * span, x1) - left);
                        const st = STATUS[r.status];
                        return (
                          <button key={r.rental_id} onClick={() => open(r)} title={`${r.customer.name} · ${st?.label}`}
                            className={`absolute top-3 flex h-8 items-center overflow-hidden rounded-lg px-2.5 text-left text-xs font-semibold text-white shadow-sm transition hover:brightness-110 ${st?.bar ?? "bg-slate-400"}`}
                            style={{ left: left + 2, width: width - 4 }}>
                            <span className="truncate">{r.customer.name} · #{r.rental_id}</span>
                          </button>
                        );
                      })}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
          <div className="flex flex-wrap gap-4 px-4 py-3 text-xs text-muted">
            {legend.map((k) => <span key={k} className="inline-flex items-center gap-1.5"><span className={`h-2.5 w-2.5 rounded-sm ${STATUS[k].bar}`} />{STATUS[k].label}</span>)}
          </div>
        </div>
      )}
    </Shell>
  );
}
