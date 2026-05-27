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
    <div className="mb-4 rounded-xl border border-amber-500/50 bg-amber-950/80 px-4 py-3 text-sm text-amber-100">
      <p className="font-semibold">Backend not connected</p>
      <p className="mt-1 text-amber-200/90">{status.message}</p>
      <p className="mt-2 text-xs text-amber-300/80">
        MCP on port 8000 is optional. Face Mesh + Build need only 8010 + this UI (5173).
      </p>
    </div>
  );
}
