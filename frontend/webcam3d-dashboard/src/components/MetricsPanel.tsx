import { usePipelineStore } from "../store/pipelineStore";

export default function MetricsPanel() {
  const { metrics, progress } = usePipelineStore();
  const cards = [
    ["Frames", metrics.frame_count], ["Matches", metrics.match_count], ["Points", metrics.point_count],
    ["Vertices", metrics.vertex_count], ["Triangles", metrics.triangle_count], ["Objects", metrics.object_count],
  ];
  return <section className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
    <div className="mb-3 flex items-center justify-between"><h2 className="font-bold text-white">Live Metrics</h2><span className="text-blue-300">{progress}%</span></div>
    <div className="mb-4 h-2 overflow-hidden rounded bg-slate-800"><div className="h-full bg-blue-500 transition-all" style={{ width: `${progress}%` }}/></div>
    <div className="grid grid-cols-2 gap-3">
      {cards.map(([k,v]) => <div key={String(k)} className="rounded-xl bg-slate-950 p-3"><p className="text-xs text-slate-500">{k}</p><p className="text-lg font-bold text-slate-100">{Number(v || 0).toLocaleString()}</p></div>)}
    </div>
  </section>;
}
