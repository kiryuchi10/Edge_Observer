import { useState } from "react";
import { Grid3x3, Loader2 } from "lucide-react";
import { fetchStitchMultiplot } from "../api/client";

type Props = {
  captureFrame?: () => string | null;
};

export default function StitchMultiViewPanel({ captureFrame }: Props) {
  const [loading, setLoading] = useState(false);
  const [multiplot, setMultiplot] = useState<string | null>(null);
  const [panels, setPanels] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);

  async function runMultiplot() {
    setLoading(true);
    setError(null);
    try {
      const image_b64 = captureFrame?.() ?? undefined;
      const r = await fetchStitchMultiplot({ image_b64, title: "2D stitch → 3D views" });
      setMultiplot(r.panels.multiplot_png_b64 ? `data:image/png;base64,${r.panels.multiplot_png_b64}` : null);
      const thumbs: Record<string, string> = {};
      for (const [k, v] of Object.entries(r.panels)) {
        if (k !== "multiplot_png_b64" && typeof v === "string") {
          thumbs[k] = `data:image/jpeg;base64,${v}`;
        }
      }
      setPanels(thumbs);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Multiplot failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="rounded-2xl border border-slate-700 bg-slate-950 p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="flex items-center gap-2 font-semibold text-white">
          <Grid3x3 size={18} className="text-violet-400" />
          2D → 3D view multiplot
        </h3>
        <button
          type="button"
          onClick={runMultiplot}
          disabled={loading}
          className="rounded-lg bg-violet-600 px-3 py-1.5 text-sm text-white hover:bg-violet-500 disabled:opacity-50"
        >
          {loading ? <Loader2 size={14} className="inline animate-spin" /> : "Generate"}
        </button>
      </div>
      <p className="mb-3 text-xs text-slate-400">
        Python matplotlib: stitched, top, facade, bottom, left/right, depth stub.
      </p>
      {error ? <p className="text-sm text-red-400">{error}</p> : null}
      {multiplot ? (
        <img src={multiplot} alt="Stitch multiplot" className="mb-3 w-full rounded-xl border border-slate-700" />
      ) : null}
      {Object.keys(panels).length > 0 ? (
        <div className="grid grid-cols-3 gap-2 sm:grid-cols-4">
          {Object.entries(panels).map(([key, src]) => (
            <figure key={key} className="overflow-hidden rounded-lg border border-slate-800">
              <img src={src} alt={key} className="aspect-video w-full object-cover" />
              <figcaption className="truncate px-1 py-0.5 text-center text-[10px] text-slate-500">{key}</figcaption>
            </figure>
          ))}
        </div>
      ) : null}
    </div>
  );
}
