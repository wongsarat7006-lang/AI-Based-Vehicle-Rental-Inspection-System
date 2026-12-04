"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { api, dt, getUser } from "@/lib/api";
import { Badge, ErrorBox, PageHead, Shell } from "@/components/ui";
import { Icon } from "@/components/icons";

/** จัดการบัญชีผู้ดูแลระบบและพนักงานตรวจสภาพ (ปิดบัญชีแทนการลบ เพื่อเก็บประวัติผู้ตรวจ) */
export default function Users() {
  const [us, setUs] = useState<any[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const blank = { name: "", email: "", password: "", role: "staff", employee_id: "", position: "พนักงานตรวจสภาพรถ" };
  const [f, setF] = useState<any>(blank);
  const [showPw, setShowPw] = useState(false);
  const me = getUser();

  const load = useCallback(() => api("/api/users").then(setUs).catch((e) => setErr(e.message)), []);
  useEffect(() => { load(); }, [load]);

  const run = async (fn: () => Promise<any>, ok: string) => {
    setErr(null); setMsg(null);
    try { await fn(); setMsg(ok); load(); } catch (e: any) { setErr(e.message); }
  };
  const create = (e: FormEvent) => {
    e.preventDefault();
    run(async () => {
      await api("/api/users", { method: "POST", json: { ...f, employee_id: f.employee_id || null } });
      setF(blank);
    }, `เพิ่มผู้ใช้ ${f.email} แล้ว`);
  };
  const toggle = (u: any) => run(() => api(`/api/users/${u.user_id}`, { method: "PATCH", json: { is_active: !u.is_active } }),
    u.is_active ? `ปิดบัญชี ${u.email} แล้ว` : `เปิดบัญชี ${u.email} แล้ว`);
  const resetPw = (u: any) => {
    const pw = window.prompt(`ตั้งรหัสผ่านใหม่ให้ ${u.email} (อย่างน้อย 6 ตัวอักษร)`);
    if (!pw) return;
    run(() => api(`/api/users/${u.user_id}`, { method: "PATCH", json: { password: pw } }), `ตั้งรหัสผ่านใหม่ให้ ${u.email} แล้ว`);
  };

  return (
    <Shell role="admin">
      <PageHead title="ผู้ใช้งาน" sub="บัญชีผู้ดูแลระบบและพนักงานตรวจสภาพรถ · ปิดบัญชีแทนการลบ เพื่อเก็บประวัติว่าใครตรวจรถคันไหน" />
      <ErrorBox error={err} />
      {msg && <div className="mb-3 rounded-xl bg-emerald-50 px-4 py-2 text-sm text-emerald-700">{msg}</div>}
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="card overflow-x-auto lg:col-span-2">
          <table className="w-full min-w-[640px]">
            <thead><tr>{["ชื่อ", "อีเมล", "บทบาท", "รหัสพนักงาน", "สร้างเมื่อ", "สถานะ", ""].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
            <tbody>{us.map((u) => (
              <tr key={u.user_id} className={u.is_active ? "" : "opacity-50"}>
                <td className="td font-semibold">{u.name}</td>
                <td className="td text-sm">{u.email}</td>
                <td className="td text-sm">{u.role === "admin" ? "ผู้ดูแลระบบ" : "พนักงาน"}</td>
                <td className="td text-sm">{u.employee_id ?? "-"}</td>
                <td className="td text-xs">{dt(u.created_at)}</td>
                <td className="td">{u.is_active ? <Badge status="available">ใช้งาน</Badge> : <Badge>ปิดบัญชี</Badge>}</td>
                <td className="td whitespace-nowrap text-xs">
                  <button className="text-brand-600" onClick={() => resetPw(u)}>รหัสผ่าน</button>
                  {u.user_id !== me?.user_id && <>{" · "}<button className={u.is_active ? "text-rose-600" : "text-emerald-600"} onClick={() => toggle(u)}>{u.is_active ? "ปิดบัญชี" : "เปิดบัญชี"}</button></>}
                </td>
              </tr>))}</tbody>
          </table>
        </div>
        <form onSubmit={create} className="card space-y-2 p-4">
          <h2 className="font-semibold">เพิ่มผู้ใช้</h2>
          <div><label className="label">ชื่อ-นามสกุล</label><input className="input" required value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} /></div>
          <div><label className="label">อีเมล (ใช้เข้าสู่ระบบ)</label><input className="input" type="email" required value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} /></div>
          <div>
            <label className="label">รหัสผ่าน (อย่างน้อย 6 ตัว)</label>
            <div className="relative">
              <input className="input" style={{ paddingRight: "2.25rem" }} type={showPw ? "text" : "password"} minLength={6} required
                value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} />
              <button type="button" onClick={() => setShowPw((s) => !s)} aria-label={showPw ? "ซ่อนรหัสผ่าน" : "แสดงรหัสผ่าน"}
                className="absolute inset-y-0 right-2.5 flex items-center text-muted hover:text-brand-700">
                <Icon name={showPw ? "eyeOff" : "eye"} />
              </button>
            </div>
          </div>
          <div><label className="label">บทบาท</label>
            <select className="input" value={f.role} onChange={(e) => setF({ ...f, role: e.target.value })}>
              <option value="staff">พนักงานตรวจสภาพรถ</option><option value="admin">ผู้ดูแลระบบ</option>
            </select></div>
          {f.role === "staff" && (
            <div className="grid grid-cols-2 gap-2">
              <div><label className="label">รหัสพนักงาน</label><input className="input" placeholder="อัตโนมัติ" value={f.employee_id} onChange={(e) => setF({ ...f, employee_id: e.target.value })} /></div>
              <div><label className="label">ตำแหน่ง</label><input className="input" value={f.position} onChange={(e) => setF({ ...f, position: e.target.value })} /></div>
            </div>
          )}
          <button className="btn-primary w-full">เพิ่มผู้ใช้</button>
        </form>
      </div>
    </Shell>
  );
}
