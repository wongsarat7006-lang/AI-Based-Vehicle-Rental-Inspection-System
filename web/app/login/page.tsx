"use client";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { api, setSession } from "@/lib/api";
import { ErrorBox } from "@/components/ui";
import { Icon, Logo } from "@/components/icons";

const FEATURES = [
  { icon: "camera", title: "ถ่าย 8 จุดพร้อมภาพนำทาง", text: "ซ้อนภาพก่อนเช่าช่วยถ่ายมุมเดิมได้แม่นยำ" },
  { icon: "scan", title: "AI แยกรอยเดิม–รอยใหม่", text: "YOLOv8 + Image Alignment + IoU Matching" },
  { icon: "shield", title: "คิดยอดตามประกันอัตโนมัติ", text: "MIN(ค่าเสียหาย, Excess) โปร่งใสทุกขั้นตอน" },
];

export default function Login() {
  const router = useRouter();
  const [email, setEmail] = useState("staff@vris.local");
  const [password, setPassword] = useState("staff1234");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true); setErr(null);
    try {
      const r = await api("/api/auth/login", { method: "POST", json: { email, password }, auth: false });
      setSession(r.access_token, r.user);
      router.replace(r.user.role === "admin" ? "/admin" : "/staff");
    } catch (e: any) { setErr(e.message === "Failed to fetch" ? "เชื่อมต่อ backend ไม่ได้ — ตรวจว่ารัน start_backend.bat อยู่" : e.message); } finally { setBusy(false); }
  };

  return (
    <div className="page-bg min-h-screen">
      <header className="mx-auto flex max-w-6xl items-center gap-2.5 px-6 py-5">
        <Logo /><span className="font-bold text-brand-700">VRIS · AI Inspection</span>
      </header>
      <main className="mx-auto grid max-w-6xl items-center gap-10 px-6 pb-16 pt-6 lg:grid-cols-[1.15fr_1fr] lg:pt-14">
        <section>
          <span className="inline-flex items-center gap-2 rounded-full border border-line bg-white px-3 py-1 text-xs text-muted shadow-sm">
            <span className="h-1.5 w-1.5 rounded-full bg-ok" />ภาคนิพนธ์ วท.บ. วิทยาการคอมพิวเตอร์ มหาวิทยาลัยพะเยา
          </span>
          <h1 className="mt-5 text-4xl font-bold leading-tight tracking-tight text-brand-700 sm:text-5xl">
            ระบบตรวจสภาพรถเช่า<br />ด้วยปัญญาประดิษฐ์
          </h1>
          <p className="mt-4 max-w-lg text-[15px] leading-relaxed text-muted">
            ตรวจสภาพรถก่อนส่งมอบและหลังคืนรถ เปรียบเทียบภาพด้วย AI ประเมินค่าเสียหาย และให้ลูกค้ายืนยันด้วยลายเซ็นอิเล็กทรอนิกส์ ลดข้อโต้แย้งระหว่างผู้เช่ากับร้านเช่ารถ
          </p>
          <div className="mt-8 grid gap-3 sm:grid-cols-3">
            {FEATURES.map((f) => (
              <div key={f.title} className="card p-4">
                <div className="mb-2 grid h-9 w-9 place-items-center rounded-xl bg-brand-50 text-brand-600"><Icon name={f.icon} /></div>
                <div className="text-sm font-semibold text-brand-700">{f.title}</div>
                <div className="mt-1 text-xs text-muted">{f.text}</div>
              </div>
            ))}
          </div>
        </section>

        <form onSubmit={submit} className="card mx-auto w-full max-w-md space-y-4 p-8">
          <div>
            <h2 className="text-xl font-bold text-brand-700">เข้าสู่ระบบ</h2>
            <p className="text-sm text-muted">สำหรับพนักงานตรวจสภาพและผู้ดูแลระบบ</p>
          </div>
          <ErrorBox error={err} />
          <div><label className="label">อีเมล</label><input className="input" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
          <div><label className="label">รหัสผ่าน</label><input type="password" className="input" value={password} onChange={(e) => setPassword(e.target.value)} /></div>
          <button className="btn-primary w-full py-3" disabled={busy}>{busy ? "กำลังเข้าสู่ระบบ…" : "เข้าสู่ระบบ"}</button>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <button type="button" className="rounded-xl border border-line p-2.5 text-left hover:border-brand-200 hover:bg-brand-50"
              onClick={() => { setEmail("staff@vris.local"); setPassword("staff1234"); }}>
              <div className="font-semibold text-brand-700">พนักงาน</div><div className="text-muted">staff@vris.local</div>
            </button>
            <button type="button" className="rounded-xl border border-line p-2.5 text-left hover:border-brand-200 hover:bg-brand-50"
              onClick={() => { setEmail("admin@vris.local"); setPassword("admin1234"); }}>
              <div className="font-semibold text-brand-700">ผู้ดูแลระบบ</div><div className="text-muted">admin@vris.local</div>
            </button>
          </div>
        </form>
      </main>
    </div>
  );
}
