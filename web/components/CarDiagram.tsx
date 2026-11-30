"use client";

/**
 * แผนผังรถมองจากด้านบน พร้อมจุดบอกตำแหน่งความเสียหาย
 * พิกัดจุดมาจาก backend (app/services/diagram.py) viewBox 0 0 200 360 หน้ารถอยู่ด้านบน
 */
type Marker = { x: number; y: number; angle: string; label?: string; no?: number; severity?: string; comparison_id?: number };

const SEV_COLOR: Record<string, string> = { minor: "#f59e0b", moderate: "#f97316", severe: "#dc2626" };

export default function CarDiagram({ diagram, mode, onPick, activeAngle, className = "" }: {
  diagram: { baseline: Marker[]; new: Marker[]; existing: Marker[] };
  mode: "pickup" | "return";
  onPick?: (angle: string) => void;
  activeAngle?: string | null;
  className?: string;
}) {
  const zones: Record<string, { x: number; y: number; w: number; h: number; label: string }> = {
    front: { x: 50, y: -16, w: 100, h: 30, label: "หน้า" },
    rear: { x: 50, y: 346, w: 100, h: 30, label: "หลัง" },
    left: { x: 0, y: 90, w: 36, h: 180, label: "ซ้าย" },
    right: { x: 164, y: 90, w: 36, h: 180, label: "ขวา" },
    front_left: { x: 0, y: 0, w: 46, h: 60, label: "" },
    front_right: { x: 154, y: 0, w: 46, h: 60, label: "" },
    rear_left: { x: 0, y: 300, w: 46, h: 60, label: "" },
    rear_right: { x: 154, y: 300, w: 46, h: 60, label: "" },
  };
  const grey = mode === "pickup" ? diagram.baseline : diagram.existing;
  const reds = mode === "return" ? diagram.new : [];

  return (
    <div className={className}>
      <svg viewBox="-6 -18 212 398" className="mx-auto h-auto w-full max-w-[260px]" role="img" aria-label="แผนผังตำแหน่งความเสียหาย">
        {/* โซนกดเลือกมุม */}
        {onPick && Object.entries(zones).map(([k, z]) => (
          <g key={k} onClick={() => onPick(k)} className="cursor-pointer">
            <rect x={z.x} y={z.y} width={z.w} height={z.h} rx={6} fill={activeAngle === k ? "#dbe7ff" : "transparent"} />
            {z.label && <text x={z.x + z.w / 2} y={k === "front" ? z.y + 9 : k === "rear" ? z.y + 26 : z.y + z.h / 2 + 3} fontSize={8} textAnchor="middle" fill="#94a3b8">{z.label}</text>}
          </g>
        ))}
        {/* ล้อ */}
        {[[30, 62], [158, 62], [30, 262], [158, 262]].map(([x, y], i) => <rect key={i} x={x} y={y} width={12} height={36} rx={4} fill="#334155" />)}
        {/* ตัวรถ */}
        <path d="M60 20 Q100 6 140 20 Q160 28 160 60 L160 300 Q160 334 140 340 Q100 352 60 340 Q40 334 40 300 L40 60 Q40 28 60 20 Z"
          fill="#f8fafc" stroke="#64748b" strokeWidth={2} />
        {/* กระจกหน้า/หลัง + หลังคา */}
        <path d="M56 104 Q100 88 144 104 L136 132 Q100 122 64 132 Z" fill="#cbd5e1" />
        <rect x={64} y={136} width={72} height={110} rx={10} fill="#e2e8f0" />
        <path d="M64 250 Q100 260 136 250 L142 276 Q100 290 58 276 Z" fill="#cbd5e1" />
        {/* กระจกมองข้าง */}
        <rect x={30} y={108} width={12} height={7} rx={2} fill="#94a3b8" />
        <rect x={158} y={108} width={12} height={7} rx={2} fill="#94a3b8" />
        {/* ไฟหน้า/ท้าย */}
        <path d="M50 30 L68 24 L66 32 Z M150 30 L132 24 L134 32 Z" fill="#fde68a" />
        <path d="M50 330 L68 336 L66 328 Z M150 330 L132 336 L134 328 Z" fill="#fca5a5" />
        <text x={100} y={60} fontSize={9} textAnchor="middle" fill="#94a3b8">▲ หน้ารถ</text>

        {grey.map((m, i) => (
          <circle key={`g${i}`} cx={m.x} cy={m.y} r={5} fill={mode === "pickup" ? "#f59e0b" : "#94a3b8"} stroke="white" strokeWidth={1.5} opacity={0.9}>
            <title>{m.label} (มีอยู่ก่อนเช่า)</title>
          </circle>
        ))}
        {reds.map((m) => (
          <g key={`r${m.no}`}>
            <circle cx={m.x} cy={m.y} r={9} fill={SEV_COLOR[m.severity ?? "severe"] ?? "#dc2626"} stroke="white" strokeWidth={2} />
            <text x={m.x} y={m.y + 3.5} fontSize={10} fontWeight={700} textAnchor="middle" fill="white">{m.no}</text>
            <title>{`#${m.no} ${m.label}`}</title>
          </g>
        ))}
      </svg>
      <div className="mt-2 flex flex-wrap justify-center gap-3 text-xs text-slate-500">
        {mode === "return" ? (
          <>
            <Legend color="#dc2626" text="รอยใหม่ (ตัวเลข = ลำดับในรายการ)" />
            <Legend color="#94a3b8" text="รอยเดิมก่อนเช่า" />
          </>
        ) : <Legend color="#f59e0b" text={`ร่องรอยเดิมที่บันทึกไว้ ${grey.length} จุด`} />}
      </div>
    </div>
  );
}

function Legend({ color, text }: { color: string; text: string }) {
  return <span className="inline-flex items-center gap-1"><span className="inline-block h-2.5 w-2.5 rounded-full" style={{ background: color }} />{text}</span>;
}
