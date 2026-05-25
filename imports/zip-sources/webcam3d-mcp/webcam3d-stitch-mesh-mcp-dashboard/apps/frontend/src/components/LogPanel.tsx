import { usePipelineStore } from "../store/pipelineStore";
export default function LogPanel() {
  const { logs } = usePipelineStore();
  return <section className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
    <h2 className="mb-3 font-bold text-white">Pipeline Logs</h2>
    <div className="max-h-56 overflow-y-auto rounded-xl bg-slate-950 p-3 font-mono text-xs">
      {logs.length === 0 ? <p className="text-slate-500">No logs yet.</p> : logs.map((l, i) => <div key={i} className="mb-1 flex gap-2"><span className="text-slate-600">{l.timestamp.slice(11,19)}</span><span className={l.level === "error" ? "text-red-400" : l.level === "warning" ? "text-yellow-400" : "text-blue-400"}>{l.level}</span><span className="text-slate-300">{l.message}</span></div>)}
    </div>
  </section>;
}
