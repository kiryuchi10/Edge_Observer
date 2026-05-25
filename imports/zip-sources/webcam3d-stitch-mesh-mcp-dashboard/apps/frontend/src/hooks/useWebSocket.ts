import { useEffect } from "react";
import { WS_BASE_URL } from "../config/appConfig";
import { usePipelineStore } from "../store/pipelineStore";

// 실시간 reconstruction 진행률 수신용 훅.
// 현재 백엔드가 long-running task를 동기 처리한다면 메시지가 제한적일 수 있습니다.
// TODO: BackgroundTasks/Celery/RQ와 연결하면 progress가 훨씬 정확해집니다.
export function useWebSocket(videoId: string | null) {
  const { setProgress, setMetrics, setStatus, addLog } = usePipelineStore();

  useEffect(() => {
    if (!videoId) return;

    const ws = new WebSocket(`${WS_BASE_URL}/api/ws/pipeline/${videoId}`);

    ws.onopen = () => addLog("info", "WebSocket connected.");
    ws.onclose = () => addLog("warning", "WebSocket disconnected.");
    ws.onerror = () => addLog("error", "WebSocket error.");

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.type !== "progress") return;
        setProgress(msg.progress || 0);
        if (msg.metrics) setMetrics(msg.metrics);
        if (msg.stage) setStatus(msg.stage);
        addLog("info", `${msg.stage}: ${msg.progress}%`);
      } catch {
        addLog("warning", "Received malformed WebSocket message.");
      }
    };

    return () => ws.close();
  }, [videoId, setProgress, setMetrics, setStatus, addLog]);
}
