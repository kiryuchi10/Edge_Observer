import { useEffect } from "react";
import { usePipelineStore } from "../store/pipelineStore";

export function useWebSocket(videoId: string | null) {
  const { setProgress, setMetrics, setStatus, addLog } = usePipelineStore();
  useEffect(() => {
    if (!videoId) return;
    const ws = new WebSocket(`ws://localhost:8000/api/ws/pipeline/${videoId}`);
    ws.onopen = () => addLog("WebSocket connected");
    ws.onmessage = (event) => {
      const message = JSON.parse(event.data);
      if (message.type === "progress") {
        setProgress(message.progress || 0);
        setMetrics(message.metrics || {});
        setStatus(message.stage || "idle");
      }
    };
    ws.onerror = () => addLog("WebSocket error", "error");
    return () => ws.close();
  }, [videoId]);
}
