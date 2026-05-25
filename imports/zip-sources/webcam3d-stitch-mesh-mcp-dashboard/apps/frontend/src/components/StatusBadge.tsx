import type { PipelineStatus } from "../types/pipeline";

const colors: Record<string, string> = {
  idle: "bg-slate-800 text-slate-300",
  uploaded: "bg-blue-900/50 text-blue-200",
  extracted: "bg-cyan-900/50 text-cyan-200",
  complete: "bg-green-900/50 text-green-200",
  error: "bg-red-900/50 text-red-200",
};

export default function StatusBadge({ status }: { status: PipelineStatus }) {
  return (
    <span className={`rounded-full px-3 py-1 text-xs font-semibold ${colors[status] || "bg-amber-900/50 text-amber-200"}`}>
      {status}
    </span>
  );
}
