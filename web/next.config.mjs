/** @type {import('next').NextConfig} */
const BACKEND = (process.env.BACKEND_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

const nextConfig = {
  images: { unoptimized: true },
  // ส่งต่อ API และไฟล์ภาพ/รายงานไปที่ FastAPI — ทั้งระบบจึงใช้โดเมนเดียว (จำเป็นสำหรับ HTTPS ผ่าน Cloudflare Tunnel)
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${BACKEND}/api/:path*` },
      { source: "/files/:path*", destination: `${BACKEND}/files/:path*` },
    ];
  },
  // การประมวลผล AI ตอนคืนรถ (8 ภาพ) บน CPU อาจนานเกินค่าเริ่มต้น 30 วินาที
  // ภาพจากกล้องมือถือบางรุ่นใหญ่เกิน 10MB (ค่าเริ่มต้น) — เกินแล้วคำขอค้างจนหมดเวลา; backend จำกัดไว้ที่ 15MB อยู่แล้ว
  experimental: { proxyTimeout: 300_000, proxyClientMaxBodySize: "20mb" },
};
export default nextConfig;
