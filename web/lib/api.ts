"use client";

// ว่าง = เรียกผ่านโดเมนเดียวกับเว็บ (next.config.mjs ส่งต่อ /api และ /files ไปที่ backend)
export const API = (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/$/, "");

/** แปลง URL แบบ relative จาก backend (เช่น /c/<token>) เป็นลิงก์เต็มสำหรับ QR / คัดลอกส่งลูกค้า */
export const absUrl = (u: string) => (typeof window === "undefined" ? u : new URL(u, window.location.origin).href);

export type User = { user_id: number; name: string; email: string; role: "admin" | "staff"; staff_id: number | null };

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  try { return localStorage.getItem("vris_token"); } catch { return null; }
}
export function getUser(): User | null {
  try { const s = localStorage.getItem("vris_user"); return s ? JSON.parse(s) : null; } catch { return null; }
}
export function setSession(token: string, user: User) {
  try { localStorage.setItem("vris_token", token); localStorage.setItem("vris_user", JSON.stringify(user)); } catch {}
}
export function logout() {
  try { localStorage.removeItem("vris_token"); localStorage.removeItem("vris_user"); } catch {}
  window.location.href = "/login";
}

export async function api<T = any>(path: string, opts: RequestInit & { json?: unknown; auth?: boolean } = {}): Promise<T> {
  const headers: Record<string, string> = { ...(opts.headers as Record<string, string> | undefined) };
  const tok = opts.auth === false ? null : getToken();
  if (tok) headers["Authorization"] = `Bearer ${tok}`;
  let body = opts.body;
  if (opts.json !== undefined) { headers["Content-Type"] = "application/json"; body = JSON.stringify(opts.json); }
  const res = await fetch(`${API}${path}`, { ...opts, headers, body });
  if (res.status === 401 && opts.auth !== false) { logout(); throw new Error("กรุณาเข้าสู่ระบบใหม่"); }
  if (!res.ok) {
    let msg = res.statusText;
    try { const j = await res.json(); msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail); } catch {}
    throw new Error(msg);
  }
  return res.json();
}

export const baht = (n: number | null | undefined) =>
  (n ?? 0).toLocaleString("th-TH", { minimumFractionDigits: 0, maximumFractionDigits: 2 }) + " ฿";

export const dt = (s?: string | null) =>
  s ? new Date(s).toLocaleString("th-TH", { dateStyle: "medium", timeStyle: "short" }) : "-";

// สีสถานะ: เขียว = ยืนยัน/พร้อม, ส้ม = รอดำเนินการ, น้ำเงินกรมท่า = กำลังดำเนินการ, เทา = เสร็จสิ้น
export const STATUS: Record<string, { label: string; cls: string; bar: string }> = {
  booked: { label: "รอส่งมอบ", cls: "bg-amber-50 text-amber-700 ring-1 ring-amber-200", bar: "bg-amber-500" },
  pre_inspected: { label: "รอลูกค้าเซ็นรับรถ", cls: "bg-amber-50 text-amber-700 ring-1 ring-amber-200", bar: "bg-amber-400" },
  picked_up: { label: "อยู่ระหว่างเช่า", cls: "bg-brand-50 text-brand-700 ring-1 ring-brand-200", bar: "bg-brand-600" },
  post_inspected: { label: "รอยืนยันผลคืนรถ", cls: "bg-orange-50 text-orange-700 ring-1 ring-orange-200", bar: "bg-orange-500" },
  closed: { label: "ปิดงาน", cls: "bg-slate-100 text-slate-600 ring-1 ring-slate-200", bar: "bg-slate-400" },
  pending_signature: { label: "รอลงนาม", cls: "bg-amber-50 text-amber-700 ring-1 ring-amber-200", bar: "bg-amber-500" },
  signed: { label: "ลงนามแล้ว", cls: "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200", bar: "bg-emerald-500" },
  draft: { label: "ฉบับร่าง", cls: "bg-slate-100 text-slate-600 ring-1 ring-slate-200", bar: "bg-slate-400" },
  available: { label: "พร้อมให้เช่า", cls: "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200", bar: "bg-emerald-500" },
  rented: { label: "ถูกเช่า", cls: "bg-brand-50 text-brand-700 ring-1 ring-brand-200", bar: "bg-brand-600" },
  maintenance: { label: "ซ่อมบำรุง", cls: "bg-rose-50 text-rose-700 ring-1 ring-rose-200", bar: "bg-rose-500" },
};

export const SEV_CLS: Record<string, string> = {
  minor: "bg-yellow-100 text-yellow-800", moderate: "bg-orange-100 text-orange-800", severe: "bg-rose-100 text-rose-800",
};
