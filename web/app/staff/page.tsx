"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { absUrl, api, dt } from "@/lib/api";
import { Badge, ErrorBox, Loading, PageHead, Shell, Stat } from "@/components/ui";
import { Icon } from "@/components/icons";

const TABS = [
  { k: "all", label: "ทั้งหมด" },
  { k: "pre", label: "รอส่งมอบ" },
  { k: "await_pickup_sign", label: "รอลูกค้าเซ็น" },
  { k: "post", label: "รอรับคืน" },
  { k: "review", label: "รอยืนยันผล" },
];

export default function StaffHome() {
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);
  const [tab, setTab] = useState("all");
  const [q, setQ] = useState("");

  useEffect(() => { api("/api/staff/jobs").then(setData).catch((e) => setErr(e.message)); }, []);

  const items = useMemo(() => {
    if (!data) return [];
    return data.items.filter((r: any) =>
      (tab === "all" || r.next_action === tab) &&
      (!q || `${r.vehicle.license_plate} ${r.customer.name} ${r.customer.phone} ${r.rental_id}`.toLowerCase().includes(q.toLowerCase())));
  }, [data, tab, q]);

  return (
    <Shell>
      <PageHead title="งานตรวจสภาพรถ" sub="คิวส่งมอบและรับคืนรถของวันนี้ ปุ่มจะเปลี่ยนตามขั้นตอนของแต่ละสัญญา" />
      <ErrorBox error={err} />
      {!data ? <Loading /> : (
        <>
          <div className="mb-4 grid grid-cols-3 gap-3">
            <Stat label="คิวรอส่งมอบ" value={data.stats.pending_pickup} tone="amber" icon="camera" />
            <Stat label="รอรับคืน" value={data.stats.awaiting_return} icon="scan" />
            <Stat label="เสร็จวันนี้" value={data.stats.done_today} tone="green" icon="check" />
          </div>
          <div className="mb-3 flex flex-col gap-2 sm:flex-row">
            <input className="input rounded-full sm:max-w-xs" placeholder="ค้นหาทะเบียน / ชื่อ / เบอร์โทร / เลขสัญญา" value={q} onChange={(e) => setQ(e.target.value)} />
            <div className="seg overflow-x-auto">
              {TABS.map((t) => (
                <button key={t.k} data-on={tab === t.k ? "1" : "0"} onClick={() => setTab(t.k)} className="whitespace-nowrap">{t.label}</button>
              ))}
            </div>
          </div>
          <div className="grid gap-3 md:grid-cols-2">
            {items.map((r: any) => <JobCard key={r.rental_id} r={r} />)}
            {!items.length && <div className="card p-8 text-center text-slate-400 md:col-span-2">ไม่มีรายการ</div>}
          </div>
        </>
      )}
    </Shell>
  );
}

function JobCard({ r }: { r: any }) {
  const href = r.next_action === "pre" ? `/staff/rentals/${r.rental_id}/capture/pre`
    : r.next_action === "post" ? `/staff/rentals/${r.rental_id}/capture/post`
    : r.next_action === "review" ? `/staff/rentals/${r.rental_id}/review`
    : `/staff/rentals/${r.rental_id}/capture/pre`;
  return (
    <div className="card card-hover flex flex-col gap-3 p-5">
      <div className="flex items-center justify-between">
        <Badge status={r.status} />
        <span className="text-xs text-slate-400">สัญญา #{r.rental_id}</span>
      </div>
      <div className="flex items-center gap-3">
        <div className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-600"><Icon name="car" /></div>
        <div>
          <div className="text-lg font-bold leading-tight text-brand-700">{r.vehicle.brand} {r.vehicle.model}</div>
          <div className="text-sm text-muted">{r.vehicle.license_plate} · สี{r.vehicle.color}</div>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-2 text-sm">
        <div><div className="label">ผู้เช่า</div>{r.customer.name}<div className="text-xs text-muted">{r.customer.phone}</div></div>
        <div><div className="label">{r.status === "picked_up" ? "กำหนดคืน" : "นัดรับรถ"}</div>{dt(r.status === "picked_up" ? r.end_date : r.start_date)}</div>
        <div className="col-span-2"><div className="label">ความคุ้มครอง</div>{r.coverage?.name ?? <span className="text-amber-600">ยังไม่เลือก</span>}</div>
      </div>
      <div className="flex gap-2">
        <Link href={href} className="btn-primary flex-1"><Icon name={r.next_action === "pre" || r.next_action === "post" ? "camera" : "check"} />{r.action_label}</Link>
        <button className="btn-ghost px-3" title="คัดลอกลิงก์ลูกค้า" onClick={() => { const u = absUrl(r.customer_link); navigator.clipboard?.writeText(u); alert("คัดลอกลิงก์ลูกค้าแล้ว\n" + u); }}><Icon name="link" /></button>
      </div>
    </div>
  );
}
