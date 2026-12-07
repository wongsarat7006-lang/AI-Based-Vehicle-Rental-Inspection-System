"use client";

import QRCode from "qrcode";
import { useEffect, useState } from "react";
import { absUrl } from "@/lib/api";

/** QR + ลิงก์ให้ลูกค้าเปิดดูภาพ/เลือกประกัน/เซ็นยืนยันบนมือถือของตัวเอง */
export default function CustomerLink({ url: raw }: { url: string }) {
  const url = absUrl(raw);
  const [src, setSrc] = useState("");
  useEffect(() => { QRCode.toDataURL(url, { width: 220, margin: 1 }).then(setSrc); }, [url]);
  return (
    <div className="flex flex-col items-center gap-2 rounded-2xl border border-line bg-slate-50/60 p-4 text-center">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      {src && <img src={src} alt="QR" className="h-44 w-44 rounded-xl border border-line bg-white p-1 shadow-sm" />}
      <div className="chip-ai">ให้ลูกค้าสแกนด้วยมือถือ</div>
      <div className="flex w-full gap-2">
        <input readOnly value={url} className="input text-xs" />
        <button className="btn-ghost" onClick={() => navigator.clipboard?.writeText(url)}>คัดลอก</button>
      </div>
    </div>
  );
}
