"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ReactNode, useEffect, useState } from "react";
import { STATUS, User, getUser, logout } from "@/lib/api";
import { Icon, Logo } from "@/components/icons";

export function Badge({ status, children }: { status?: string; children?: ReactNode }) {
  const s = status ? STATUS[status] : undefined;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ${s?.cls ?? "bg-slate-100 text-slate-700"}`}>
      {s?.bar && <span className={`h-1.5 w-1.5 rounded-full ${s.bar}`} />}
      {children ?? s?.label ?? status}
    </span>
  );
}

export function Stat({ label, value, sub, tone = "brand", icon }: { label: string; value: ReactNode; sub?: ReactNode; tone?: string; icon?: string }) {
  const tones: Record<string, string> = {
    brand: "text-brand-700", amber: "text-amber-600", green: "text-emerald-600", rose: "text-rose-600",
  };
  const chips: Record<string, string> = {
    brand: "bg-brand-50 text-brand-600", amber: "bg-amber-50 text-amber-600", green: "bg-emerald-50 text-emerald-600", rose: "bg-rose-50 text-rose-600",
  };
  return (
    <div className="card card-hover p-5">
      <div className="flex items-start justify-between gap-2">
        <div className="text-xs font-semibold text-muted">{label}</div>
        {icon && <div className={`grid h-8 w-8 shrink-0 place-items-center rounded-full ${chips[tone]}`}><Icon name={icon} className="h-4 w-4" /></div>}
      </div>
      <div className={`stat-value mt-2.5 ${tones[tone]}`}>{value}</div>
      {sub && <div className="mt-2 text-xs text-muted">{sub}</div>}
    </div>
  );
}

export function ErrorBox({ error }: { error?: string | null }) {
  if (!error) return null;
  return <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>;
}

export function Loading() {
  return <div className="py-16 text-center text-slate-400">กำลังโหลด…</div>;
}

/** ภาพพร้อมกรอบความเสียหาย (bbox อยู่ในพิกัดพิกเซลของภาพต้นฉบับ) */
export function BoxImage({ url, width, height, boxes, className = "" }: {
  url: string; width?: number | null; height?: number | null; className?: string;
  boxes: { bbox: number[]; label?: string; color?: string; dashed?: boolean }[];
}) {
  const W = width || 1, H = height || 1;
  return (
    <div className={`relative overflow-hidden rounded-xl bg-slate-200 ${className}`}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={url} alt="" className="block h-auto w-full" />
      {width && height && (
        <svg viewBox={`0 0 ${W} ${H}`} className="pointer-events-none absolute inset-0 h-full w-full" preserveAspectRatio="none">
          {boxes.map((b, i) => (
            <g key={i}>
              <rect x={b.bbox[0]} y={b.bbox[1]} width={b.bbox[2]} height={b.bbox[3]} fill="none"
                stroke={b.color || "#ef4444"} strokeWidth={Math.max(2, W / 300)} strokeDasharray={b.dashed ? `${W / 80}` : undefined} />
              {b.label && (
                <text x={b.bbox[0]} y={Math.max(W / 45, b.bbox[1] - W / 160)} fill={b.color || "#ef4444"}
                  fontSize={W / 45} fontWeight={700} style={{ paintOrder: "stroke", stroke: "white", strokeWidth: W / 300 }}>
                  {b.label}
                </text>
              )}
            </g>
          ))}
        </svg>
      )}
    </div>
  );
}

const NAV: Record<"admin" | "staff", { href: string; label: string; icon: string }[]> = {
  admin: [
    { href: "/admin", label: "ภาพรวม", icon: "dashboard" },
    { href: "/admin/calendar", label: "ปฏิทินการเช่า", icon: "calendar" },
    { href: "/staff", label: "งานตรวจสภาพ", icon: "scan" },
    { href: "/admin/fleet", label: "รถและสัญญาเช่า", icon: "car" },
    { href: "/admin/pricing", label: "ราคาและประกัน", icon: "tag" },
    { href: "/admin/reports", label: "รายงาน", icon: "report" },
    { href: "/admin/users", label: "ผู้ใช้งาน", icon: "users" },
  ],
  staff: [
    { href: "/staff", label: "งานตรวจสภาพ", icon: "scan" },
  ],
};

export function Shell({ children, role }: { children: ReactNode; role?: "admin" | "staff" }) {
  const [user, setUser] = useState<User | null>(null);
  const [open, setOpen] = useState(false);
  const router = useRouter();
  const path = usePathname();
  useEffect(() => {
    const u = getUser();
    if (!u) { router.replace("/login"); return; }
    if (role === "admin" && u.role !== "admin") { router.replace("/staff"); return; }
    setUser(u);
  }, [role, router]);
  useEffect(() => setOpen(false), [path]);
  if (!user) return <Loading />;
  const items = NAV[user.role];
  const active = (href: string) => path === href || (href !== "/admin" && href !== "/staff" && path.startsWith(href)) || (href === "/staff" && path.startsWith("/staff"));

  const side = (
    <div className="flex h-full flex-col gap-1 p-4">
      <Link href={user.role === "admin" ? "/admin" : "/staff"} className="mb-4 flex items-center gap-2.5 px-2">
        <Logo />
        <div className="leading-tight">
          <div className="text-[15px] font-bold text-brand-700">VRIS · AI Inspection</div>
          <div className="text-[11px] text-muted">ระบบตรวจสภาพรถเช่า</div>
        </div>
      </Link>
      {items.map((n) => (
        <Link key={n.href} href={n.href}
          className={`group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition duration-200 ease-snap ${active(n.href) ? "bg-brand-600 font-semibold text-white shadow-[0_6px_16px_-4px_rgba(28,57,142,.55)]" : "text-slate-600 hover:bg-white hover:text-brand-700"}`}>
          <span className={`grid h-7 w-7 shrink-0 place-items-center rounded-lg transition ${active(n.href) ? "bg-white/15" : "bg-transparent group-hover:bg-brand-50"}`}>
            <Icon name={n.icon} className="h-[17px] w-[17px]" />
          </span>
          {n.label}
        </Link>
      ))}
      <div className="mt-auto rounded-2xl border border-line bg-white p-3">
        <div className="flex items-center gap-2.5">
          <div className="grid h-9 w-9 place-items-center rounded-full bg-brand-100 text-sm font-bold text-brand-700">{user.name.slice(0, 1)}</div>
          <div className="min-w-0 flex-1 leading-tight">
            <div className="truncate text-sm font-semibold">{user.name}</div>
            <div className="text-[11px] text-muted">{user.role === "admin" ? "ผู้ดูแลระบบ" : "พนักงานตรวจสภาพ"}</div>
          </div>
          <button onClick={logout} title="ออกจากระบบ" className="rounded-lg p-1.5 text-muted hover:bg-rose-50 hover:text-rose-600"><Icon name="logout" /></button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="page-bg min-h-screen lg:pl-64">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-line bg-slate-50/90 shadow-[1px_0_0_rgba(16,24,64,.03)] backdrop-blur lg:block">{side}</aside>
      <header className="sticky top-0 z-30 flex items-center gap-3 border-b border-line bg-white/90 px-4 py-3 backdrop-blur lg:hidden">
        <button onClick={() => setOpen(true)} className="rounded-lg p-1.5 hover:bg-slate-100" aria-label="เมนู"><Icon name="menu" /></button>
        <Logo className="h-7 w-7" /><span className="font-bold text-brand-700">VRIS · AI Inspection</span>
      </header>
      {open && (
        <div className="fixed inset-0 z-40 lg:hidden" onClick={() => setOpen(false)}>
          <div className="absolute inset-0 bg-slate-900/30" />
          <aside className="absolute inset-y-0 left-0 w-72 bg-slate-50" onClick={(e) => e.stopPropagation()}>{side}</aside>
        </div>
      )}
      <main className="mx-auto max-w-7xl px-4 py-6 lg:px-8 lg:py-8">{children}</main>
    </div>
  );
}

export function PageHead({ title, sub, actions }: { title: ReactNode; sub?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="h-page">{title}</h1>
        {sub && <p className="mt-1 text-sm text-muted">{sub}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  );
}
