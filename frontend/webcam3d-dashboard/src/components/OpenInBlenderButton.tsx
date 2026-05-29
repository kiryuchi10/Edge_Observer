import { useState } from "react";
import { Box } from "lucide-react";
import { formatApiError, mcpOpenBlender, mcpOpenMeshInBlender, openBlender } from "../api/client";
import { usePipelineStore } from "../store/pipelineStore";

type Props = {
  meshUrl?: string | null;
  projectId?: string | null;
  objectId?: string | null;
  videoId?: string | null;
  label?: string;
};

export default function OpenInBlenderButton({
  meshUrl,
  projectId,
  objectId,
  videoId,
  label = "Open in Blender",
}: Props) {
  const { addLog, lastObjectId } = usePipelineStore();
  const [busy, setBusy] = useState(false);
  const oid = objectId ?? lastObjectId;

  async function run() {
    setBusy(true);
    try {
      const r = await openBlender({
        meshUrl: meshUrl || undefined,
        projectId: projectId || undefined,
        objectId: oid || undefined,
        videoId: videoId || undefined,
      });
      if (r.status === "success") {
        addLog(r.message + (r.pid ? ` (PID ${r.pid})` : ""));
      } else {
        addLog(r.message, "error");
      }
    } catch (e: unknown) {
      try {
        const mcp = await mcpOpenBlender({
          meshUrl: meshUrl || undefined,
          projectId: projectId || undefined,
          objectId: oid || undefined,
          videoId: videoId || undefined,
        });
        if (mcp?.status === "success") addLog(`MCP: ${mcp.message}`);
        else {
          const legacy = await mcpOpenMeshInBlender({
            meshUrl: meshUrl || undefined,
            projectId: projectId || undefined,
            objectId: oid || undefined,
            videoId: videoId || undefined,
          });
          if (legacy?.status === "success") addLog(`MCP: ${legacy.message}`);
          else addLog(formatApiError(e), "error");
        }
      } catch (e2: unknown) {
        addLog(formatApiError(e2), "error");
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <button
      type="button"
      disabled={busy}
      onClick={run}
      className="flex items-center gap-2 rounded-xl bg-orange-600 px-4 py-2 text-sm font-semibold text-white hover:bg-orange-500 disabled:opacity-50"
    >
      <Box size={16} />
      {busy ? "Launching…" : label}
    </button>
  );
}
