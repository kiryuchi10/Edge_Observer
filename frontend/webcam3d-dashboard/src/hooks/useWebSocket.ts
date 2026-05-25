import { useEffect } from "react";
import { usePipelineStore } from "../store/pipelineStore";

export function useWebSocket(videoId: string | null) {
  const { setProgress, setMetrics, setStatus, addLog } = usePipelineStore();
  useEffect(() => {
    if (!videoId) return;
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const ws = new WebSocket(`${protocol}//${window.location.host}/api/ws/pipeline/${videoId}`);
    ws.onopen = () => addLog("WebSocket connected");
    ws.onmessage = (event) => {
      const message = JSON.parse(event.data);
      if (message.type === "progress") {
        setProgress(message.progress || 0);
        setMetrics(message.metrics || {});
        setStatus(message.stage || "idle");
      }
    };
    ws.onerror = () => addLog("WebSocket error (is webcam3d-backend on :8010?)", "error");
    return () => ws.close();
  }, [videoId]);
}
