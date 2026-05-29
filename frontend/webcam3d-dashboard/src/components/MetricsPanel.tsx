import { usePipelineStore } from "../store/pipelineStore";

export default function MetricsPanel() {
  const { metrics, progress } = usePipelineStore();
  const cards = [
    ["Frames", metrics.frame_count], ["Matches", metrics.match_count], ["Points", metrics.point_count],
    ["Vertices", metrics.vertex_count], ["Triangles", metrics.triangle_count], ["Objects", metrics.object_count],
  ];
  return <section className="rounded-2xl border border-amber-800/40 bg-[#24170f] p-5 shadow-[0_8px_20px_rgba(245,158,11,0.12)]">
    <div className="mb-3 flex items-center justify-between"><h2 className="font-bold text-amber-100">Live Metrics</h2><span className="text-orange-300">{progress}%</span></div>
    <div className="mb-4 h-2 overflow-hidden rounded bg-[#3b2819]"><div className="h-full bg-gradient-to-r from-orange-500 to-amber-400 transition-all" style={{ width: `${progress}%` }}/></div>
    <div className="grid grid-cols-2 gap-3">
      {cards.map(([k,v]) => <div key={String(k)} className="rounded-xl border border-amber-700/20 bg-[#1a120b] p-3"><p className="text-xs text-amber-200/60">{k}</p><p className="text-lg font-bold text-amber-50">{Number(v || 0).toLocaleString()}</p></div>)}
    </div>
  </section>;
}
