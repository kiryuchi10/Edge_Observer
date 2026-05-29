import { useEffect, useState } from "react";
import { checkApiHealth } from "../api/client";

export default function BackendStatusBanner() {
  const [status, setStatus] = useState<{ ok: boolean; message: string } | null>(null);

  useEffect(() => {
    let cancelled = false;
    const poll = async () => {
      const s = await checkApiHealth();
      if (!cancelled) setStatus(s);
    };
    poll();
    const id = window.setInterval(poll, 15000);
    return () => {
      cancelled = true;
      window.clearInterval(id);
    };
  }, []);

  if (!status || status.ok) return null;

  return (
    <div className="mb-4 rounded-xl border border-orange-400/50 bg-gradient-to-r from-[#5a2508]/90 to-[#7a2f09]/90 px-4 py-3 text-sm text-amber-50 shadow-[0_8px_18px_rgba(249,115,22,0.25)]">
      <p className="font-semibold">Backend not connected</p>
      <p className="mt-1 text-amber-200/90">{status.message}</p>
      <ol className="mt-2 list-decimal pl-5 text-xs text-amber-100/90">
        <li>Run <code className="rounded bg-black/25 px-1">.\scripts\start_unified_demo.ps1</code></li>
        <li>Check <code className="rounded bg-black/25 px-1">http://127.0.0.1:8000/api/health</code></li>
        <li>Refresh UI on <code className="rounded bg-black/25 px-1">http://localhost:5173</code></li>
      </ol>
      <p className="mt-2 text-xs text-amber-300/80">
        Unified backend on :8000 serves Webcam3D API, MCP, and mesh-stitch. KPI dashboard uses :5180.
      </p>
    </div>
  );
}
