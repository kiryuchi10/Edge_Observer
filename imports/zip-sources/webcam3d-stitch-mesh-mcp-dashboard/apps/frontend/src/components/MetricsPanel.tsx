import { usePipelineStore } from "../store/pipelineStore";

export default function MetricsPanel() {
  const { metrics, progress } = usePipelineStore();
  const cards = [
    ["Frames", metrics.frame_count ?? 0],
    ["Matches", metrics.good_matches ?? metrics.raw_matches ?? 0],
    ["Inliers", metrics.inliers ?? "-"],
    ["Points", metrics.point_count ?? 0],
    ["Vertices", metrics.vertex_count ?? 0],
    ["Triangles", metrics.triangle_count ?? 0],
    ["Quality", metrics.quality_grade ?? "-"],
  ];

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-lg font-bold text-white">Metrics</h2>
        <span className="text-sm text-blue-300">{progress}%</span>
      </div>
      <div className="mb-4 h-2 overflow-hidden rounded-full bg-slate-800">
        <div className="h-full bg-blue-500 transition-all" style={{ width: `${progress}%` }} />
      </div>
      <div className="grid grid-cols-2 gap-2">
        {cards.map(([label, value]) => (
          <div key={label} className="rounded-xl bg-slate-800 p-3">
            <div className="text-xs text-slate-400">{label}</div>
            <div className="mt-1 text-lg font-bold text-white">{String(value)}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
