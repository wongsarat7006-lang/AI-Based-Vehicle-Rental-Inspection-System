"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { api, baht, dt } from "@/lib/api";
import { Badge, ErrorBox, Loading, PageHead, Shell, Stat } from "@/components/ui";

/** รายงานและสถิติการตรวจสอบตามรอบสัญญา */
export default function Reports() {
  const [rs, setRs] = useState<any[] | null>(null);
  const [details, setDetails] = useState<Record<number, any>>({});
  const [err, setErr] = useState<string | null>(null);
  const [month, setMonth] = useState(new Date().toISOString().slice(0, 7));

  useEffect(() => {
    api("/api/rentals").then(async (list) => {
      setRs(list);
      const done = list.filter((r: any) => ["post_inspected", "closed", "pre_inspected", "picked_up"].includes(r.status));
      const ds = await Promise.all(done.map((r: any) => api(`/api/rentals/${r.rental_id}`)));
      setDetails(Object.fromEntries(ds.map((d: any) => [d.rental_id, d])));
    }).catch((e) => setErr(e.message));
  }, []);

  const rows = useMemo(() => (rs ?? []).filter((r) => r.start_date.slice(0, 7) === month), [rs, month]);
  const sum = rows.reduce((a, r) => {
    const d = details[r.rental_id];
    const ret = d?.reports?.return;
    a.damage += ret?.total_damage ?? 0; a.cust += ret?.customer_liability ?? 0;
    a.withDamage += ret && ret.total_damage > 0 ? 1 : 0;
    return a;
  }, { damage: 0, cust: 0, withDamage: 0 });

  return (
    <Shell role="admin">
      <PageHead title="รายงานตามรอบสัญญา" sub="สรุปความเสียหายและยอดที่ลูกค้ารับผิดชอบรายเดือน พร้อมไฟล์ PDF"
        actions={<input type="month" className="input w-44 rounded-full" value={month} onChange={(e) => setMonth(e.target.value)} />} />
      <ErrorBox error={err} />
      {!rs ? <Loading /> : (
        <>
          <div className="mb-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat label="สัญญาในเดือน" value={rows.length} icon="report" />
            <Stat label="สัญญาที่พบความเสียหาย" value={sum.withDamage} tone="rose" icon="alert" />
            <Stat label="ค่าเสียหายรวม" value={baht(sum.damage)} tone="amber" icon="tag" />
            <Stat label="ลูกค้ารับผิดชอบรวม" value={baht(sum.cust)} tone="green" icon="check" />
          </div>
          <div className="card overflow-x-auto">
            <table className="w-full min-w-[860px]">
              <thead><tr>{["สัญญา", "รถ", "ผู้เช่า", "ช่วงเช่า", "รับรถ", "คืนรถ", "ความเสียหายใหม่", "ลูกค้าจ่าย", "PDF"].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
              <tbody>
                {rows.map((r) => {
                  const d = details[r.rental_id];
                  const p = d?.reports?.pickup, ret = d?.reports?.return;
                  return (
                    <tr key={r.rental_id}>
                      <td className="td"><Link className="text-brand-600" href={`/staff/rentals/${r.rental_id}/review`}>#{r.rental_id}</Link></td>
                      <td className="td">{r.vehicle.license_plate}</td>
                      <td className="td">{r.customer.name}</td>
                      <td className="td text-xs">{dt(r.start_date)}<br />{dt(r.end_date)}</td>
                      <td className="td">{p ? <Badge status={p.status} /> : <Badge status={r.status} />}</td>
                      <td className="td">{ret ? <Badge status={ret.status} /> : "-"}</td>
                      <td className="td">{d ? d.comparisons.filter((c: any) => c.is_new_damage && c.assessment?.status !== "rejected").length : "-"}</td>
                      <td className="td font-semibold">{ret ? baht(ret.customer_liability) : "-"}</td>
                      <td className="td text-xs">
                        {p && <a className="text-brand-600" href={p.pdf_url} target="_blank">รับรถ</a>}
                        {ret && <> · <a className="text-brand-600" href={ret.pdf_url} target="_blank">คืนรถ</a></>}
                      </td>
                    </tr>
                  );
                })}
                {!rows.length && <tr><td colSpan={9} className="td py-8 text-center text-slate-400">ไม่มีสัญญาในเดือนนี้</td></tr>}
              </tbody>
            </table>
          </div>
        </>
      )}
    </Shell>
  );
}
