import { useCallback, useMemo, useState } from "react";
import { Eye, EyeOff, GripVertical } from "lucide-react";

const PANEL_META: { id: string; label: string; defaultX: number; defaultY: number }[] = [
  { id: "stitched_full", label: "Overall", defaultX: 8, defaultY: 8 },
  { id: "facade", label: "Facade (front)", defaultX: 280, defaultY: 8 },
  { id: "top", label: "Top", defaultX: 8, defaultY: 200 },
  { id: "bottom", label: "Bottom", defaultX: 280, defaultY: 200 },
  { id: "left", label: "Left", defaultX: 8, defaultY: 392 },
  { id: "right", label: "Right", defaultX: 280, defaultY: 392 },
  { id: "depth_stub", label: "Depth", defaultX: 552, defaultY: 8 },
  { id: "multiplot_png_b64", label: "Grid summary", defaultX: 552, defaultY: 200 },
];

type PanelState = {
  id: string;
  label: string;
  x: number;
  y: number;
  visible: boolean;
};

function imgSrc(panels: Record<string, string>, id: string): string | null {
  const raw = panels[id];
  if (!raw) return null;
  if (id === "multiplot_png_b64") return `data:image/png;base64,${raw}`;
  return `data:image/jpeg;base64,${raw}`;
}

type Props = {
  panels: Record<string, string>;
};

export default function PipelineMultiViewBoard({ panels }: Props) {
  const initial = useMemo(
    () =>
      PANEL_META.filter((m) => panels[m.id]).map((m) => ({
        id: m.id,
        label: m.label,
        x: m.defaultX,
        y: m.defaultY,
        visible: true,
      })),
    [panels],
  );

  const [layout, setLayout] = useState<PanelState[]>(initial);
  const [drag, setDrag] = useState<{ id: string; ox: number; oy: number } | null>(null);

  const toggle = (id: string) => {
    setLayout((prev) => prev.map((p) => (p.id === id ? { ...p, visible: !p.visible } : p)));
  };

  const onPointerDown = (id: string, e: React.PointerEvent) => {
    const p = layout.find((x) => x.id === id);
    if (!p) return;
    setDrag({ id, ox: e.clientX - p.x, oy: e.clientY - p.y });
    (e.target as HTMLElement).setPointerCapture(e.pointerId);
  };

  const onPointerMove = useCallback(
    (e: React.PointerEvent) => {
      if (!drag) return;
      setLayout((prev) =>
        prev.map((p) =>
          p.id === drag.id
            ? { ...p, x: Math.max(0, e.clientX - drag.ox), y: Math.max(0, e.clientY - drag.oy) }
            : p,
        ),
      );
    },
    [drag],
  );

  const onPointerUp = () => setDrag(null);

  return (
    <section className="rounded-2xl border border-slate-700 bg-slate-950 p-4">
      <h3 className="mb-2 text-lg font-semibold text-white">2D → 3D view board</h3>
      <p className="mb-3 text-xs text-slate-400">
        드래그로 패널 이동 · 체크로 표시/숨김 (top, facade, bottom, overall, sides, depth)
      </p>
      <div className="mb-3 flex flex-wrap gap-2">
        {layout.map((p) => (
          <button
            key={p.id}
            type="button"
            onClick={() => toggle(p.id)}
            className={`flex items-center gap-1 rounded-lg px-2 py-1 text-xs ${
              p.visible ? "bg-violet-600 text-white" : "bg-slate-800 text-slate-400"
            }`}
          >
            {p.visible ? <Eye size={12} /> : <EyeOff size={12} />}
            {p.label}
          </button>
        ))}
      </div>
      <div
        className="relative h-[520px] overflow-hidden rounded-xl border border-slate-800 bg-slate-900"
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerLeave={onPointerUp}
      >
        {layout
          .filter((p) => p.visible)
          .map((p) => {
            const src = imgSrc(panels, p.id);
            if (!src) return null;
            const w = p.id === "multiplot_png_b64" ? 320 : 240;
            const h = p.id === "multiplot_png_b64" ? 200 : 160;
            return (
              <div
                key={p.id}
                className="absolute overflow-hidden rounded-lg border border-slate-600 bg-black shadow-lg"
                style={{ left: p.x, top: p.y, width: w, height: h + 28 }}
              >
                <div
                  className="flex cursor-grab items-center gap-1 bg-slate-800 px-2 py-1 text-[10px] text-slate-200 active:cursor-grabbing"
                  onPointerDown={(e) => onPointerDown(p.id, e)}
                >
                  <GripVertical size={12} />
                  {p.label}
                </div>
                <img src={src} alt={p.label} className="h-full w-full object-cover" style={{ height: h }} />
              </div>
            );
          })}
      </div>
    </section>
  );
}
