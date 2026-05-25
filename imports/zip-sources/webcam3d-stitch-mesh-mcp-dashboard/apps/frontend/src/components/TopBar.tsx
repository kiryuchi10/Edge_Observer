import { RotateCcw, Server } from "lucide-react";
import { useApiHealth } from "../hooks/useApiHealth";
import { usePipelineStore } from "../store/pipelineStore";

export default function TopBar() {
  const { isOnline, features, refresh } = useApiHealth();
  const { resetPipeline } = usePipelineStore();

  return (
    <div className="mb-4 rounded-2xl border border-slate-800 bg-slate-900 p-4">
      <div className="flex items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-white">
            <Server size={18} />
            <span className="font-semibold">Backend / edge-agent ML readiness</span>
            <span className={isOnline ? "text-green-400" : "text-red-400"}>
              {isOnline ? "온라인" : "오프라인"}
            </span>
          </div>
          <div className="mt-2 flex flex-wrap gap-2 text-xs text-slate-400">
            {(features.length ? features : ["upload", "reconstruct", "modeling-command"]).map((f) => (
              <span key={f} className="rounded-full bg-slate-800 px-2 py-1">{f}</span>
            ))}
          </div>
        </div>
        <div className="flex gap-2">
          <button onClick={refresh} className="rounded-xl bg-slate-800 px-4 py-2 text-sm text-white hover:bg-slate-700">
            상태 다시 확인
          </button>
          <button onClick={resetPipeline} className="inline-flex items-center gap-2 rounded-xl bg-slate-800 px-4 py-2 text-sm text-white hover:bg-slate-700">
            <RotateCcw size={16} /> Reset
          </button>
        </div>
      </div>
    </div>
  );
}
