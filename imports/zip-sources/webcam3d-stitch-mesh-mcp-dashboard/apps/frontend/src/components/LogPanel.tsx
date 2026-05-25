import { useEffect, useRef } from "react";
import { usePipelineStore } from "../store/pipelineStore";

const levelClass: Record<string, string> = {
  info: "text-blue-300",
  warning: "text-amber-300",
  error: "text-red-300",
  success: "text-green-300",
};

export default function LogPanel() {
  const { logs, clearLogs } = usePipelineStore();
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [logs]);

  function exportLogs() {
    const text = logs.map((l) => `[${l.timestamp}] ${l.level.toUpperCase()} ${l.message}`).join("\n");
    const blob = new Blob([text], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "webcam3d-pipeline-logs.txt";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-lg font-bold text-white">Pipeline logs</h2>
        <div className="flex gap-2">
          <button onClick={exportLogs} className="rounded-lg bg-slate-800 px-3 py-1 text-xs text-slate-200 hover:bg-slate-700">Export</button>
          <button onClick={clearLogs} className="rounded-lg bg-slate-800 px-3 py-1 text-xs text-slate-200 hover:bg-slate-700">Clear</button>
        </div>
      </div>
      <div className="h-64 overflow-auto rounded-xl bg-slate-950 p-3 font-mono text-xs">
        {logs.map((log) => (
          <div key={log.id} className="mb-1 flex gap-2">
            <span className="w-20 shrink-0 text-slate-500">{log.timestamp.split("T")[1]?.slice(0, 8)}</span>
            <span className={`w-16 shrink-0 ${levelClass[log.level]}`}>{log.level}</span>
            <span className="text-slate-300">{log.message}</span>
          </div>
        ))}
        <div ref={endRef} />
      </div>
    </div>
  );
}
