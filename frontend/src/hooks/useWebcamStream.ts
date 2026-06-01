import { useCallback, useEffect, useRef } from "react";
import { useReconPipelineStore } from "../stores/reconPipelineStore";

const WS = `ws://${location.hostname}:8000/ws/stream`;

export function useWebcamStream(enabled: boolean) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const lastTick = useRef(0);
  const {
    setDetections,
    setCounts,
    setMetrics,
    pushLog,
    logPaused,
    setStageIdx,
    running,
  } = useReconPipelineStore();

  useEffect(() => {
    if (!enabled) return;
    let stream: MediaStream | null = null;
    (async () => {
      stream = await navigator.mediaDevices.getUserMedia({ video: { width: 1280, height: 720 } });
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
    })();
    return () => stream?.getTracks().forEach((t) => t.stop());
  }, [enabled]);

  const tick = useCallback(() => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    const ws = wsRef.current;
    if (!video || !canvas || !ws || ws.readyState !== WebSocket.OPEN || video.readyState < 2) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    canvas.width = video.videoWidth || 480;
    canvas.height = video.videoHeight || 270;
    ctx.drawImage(video, 0, 0);
    const b64 = canvas.toDataURL("image/jpeg", 0.8).split(",")[1];
    ws.send(JSON.stringify({ frame: b64, timestamp: Date.now() / 1000 }));
  }, []);

  useEffect(() => {
    if (!enabled) return;
    const ws = new WebSocket(WS);
    wsRef.current = ws;
    ws.onopen = () => {
      if (!logPaused) pushLog({ time: new Date().toLocaleTimeString(), level: "INFO", message: "WebSocket /ws/stream connected" });
    };
    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      const now = performance.now();
      if (lastTick.current) {
        const fps = 1000 / (now - lastTick.current);
        setMetrics({ fps });
      }
      lastTick.current = now;

      if (msg.detections) {
        setDetections(msg.detections.map((d: { cls: string; conf: number; bbox: number[] }) => ({ ...d, selected: false })));
        setMetrics({ detMs: msg.metrics?.det_ms ?? 4 });
        setStageIdx(1);
      }
      if (msg.status?.fragment_frames != null) {
        setCounts(msg.status.fragment_frames, Math.floor(msg.status.fragment_frames / 9));
        setMetrics({ voxels: msg.metrics?.voxels ?? 0, segMs: msg.metrics?.seg_ms ?? 18, iou: msg.metrics?.iou ?? 0.85 });
        if (msg.status.tracker_initialized) setStageIdx(2);
      }
      if (msg.log && !logPaused) pushLog(msg.log);
    };
    const id = window.setInterval(tick, 1000 / 15);
    return () => {
      clearInterval(id);
      ws.close();
    };
  }, [enabled, tick, setDetections, setCounts, setMetrics, pushLog, logPaused, setStageIdx]);

  return { videoRef, canvasRef, overlaySrc: null as string | null, connected: enabled && running };
}
