import { useEffect, useRef, useState } from "react";
import { STAGES, useReconPipelineStore } from "../../stores/reconPipelineStore";
import { useWebcamStream } from "../../hooks/useWebcamStream";
import { useMeshSocket } from "../../hooks/useMeshSocket";
import MeshViewport from "./MeshViewport";

function MetricCard({ label, val, unit, color }: { label: string; val: string; unit?: string; color: string }) {
  return (
    <div className="rounded-md p-2 border border-[#1f2937]" style={{ background: "#111827" }}>
      <div className="text-[8px] uppercase tracking-wider text-[#6b7280] mb-1">{label}</div>
      <div className="flex items-baseline gap-1">
        <span className="text-lg font-medium" style={{ color }}>{val}</span>
        {unit && <span className="text-[9px] text-[#4b5563]">{unit}</span>}
      </div>
    </div>
  );
}

export default function Recon3dDashboard() {
  const store = useReconPipelineStore();
  const { running, detections, stageIdx, connections, fps, detMs, segMs, reconMs, iou, keyframes, fragments, meshes, meshId, logs, logPaused } = store;
  const { setConnections, setLogs, setRunning, setStageIdx, pushLog, selectDetection, setLogPaused, setMetrics } = store;
  const { videoRef, canvasRef, connected } = useWebcamStream(running);
  const { reconstruct, pushBlender } = useMeshSocket();
  const previewRef = useRef<HTMLCanvasElement>(null);
  const [show3d, setShow3d] = useState(false);
  const [edgeMode, setEdgeMode] = useState(false);

  useEffect(() => {
    const poll = async () => {
      try {
        const [conn, logRes] = await Promise.all([
          fetch("/api/pipeline/connections").then((r) => r.json()),
          fetch("/api/pipeline/logs").then((r) => r.json()),
        ]);
        if (conn.items) setConnections(conn.items);
        if (logRes.lines) setLogs(logRes.lines);
        const edge = await fetch("/api/pipeline/edge-status").then((r) => r.json()).catch(() => null);
        if (edge) setEdgeMode(Boolean(edge.edge_mode));
      } catch {
        /* backend offline */
      }
    };
    poll();
    const id = window.setInterval(poll, 3000);
    return () => clearInterval(id);
  }, [setConnections, setLogs]);

  useEffect(() => {
    const canvas = previewRef.current;
    const video = videoRef.current;
    if (!canvas || !video || !running) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const draw = () => {
      if (video.readyState >= 2) {
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        detections.forEach((d) => {
          const [x1, y1, x2, y2] = d.bbox;
          const sx = canvas.width / (video.videoWidth || 480);
          const sy = canvas.height / (video.videoHeight || 270);
          ctx.strokeStyle = d.selected ? "#818cf8" : "#22d3ee";
          ctx.lineWidth = d.selected ? 2 : 1;
          ctx.strokeRect(x1 * sx, y1 * sy, (x2 - x1) * sx, (y2 - y1) * sy);
          ctx.fillStyle = d.selected ? "#818cf8" : "#22d3ee";
          ctx.font = "bold 9px monospace";
          ctx.fillText(`${d.cls} ${Math.round(d.conf * 100)}%`, x1 * sx + 2, y1 * sy - 2);
        });
      }
      requestAnimationFrame(draw);
    };
    draw();
  }, [running, detections, videoRef]);

  const toggleStart = () => {
    const next = !running;
    setRunning(next);
    if (next) pushLog({ time: new Date().toLocaleTimeString(), level: "INFO", message: "Pipeline started" });
    else {
      setStageIdx(0);
      setMetrics({ fps: 0 });
    }
  };

  const selectDet = async (idx: number) => {
    selectDetection(idx);
    const d = detections[idx];
    if (!d) return;
    await fetch("/api/select-object", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cls: d.cls, bbox: d.bbox }),
    });
    const canvas = canvasRef.current;
    if (canvas) {
      const b64 = canvas.toDataURL("image/jpeg", 0.85).split(",")[1];
      await fetch("/api/select-object/init-frame", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ frame: b64, bbox: d.bbox }),
      });
    }
    pushLog({ time: new Date().toLocaleTimeString(), level: "INFO", message: `Selected ${d.cls} for SiamMask` });
  };

  const stage = running ? STAGES[stageIdx % STAGES.length] : null;

  return (
    <div className="min-h-screen p-4" style={{ background: "#030712", fontFamily: "system-ui, sans-serif" }}>
      <div className="rounded-lg overflow-hidden border border-[#1f2937]">
        {/* Top bar */}
        <div className="flex items-center gap-3 px-3 h-11" style={{ background: "#060e1f", borderBottom: "1px solid #1f2937" }}>
          <div className="w-6 h-6 rounded flex items-center justify-center text-xs font-medium text-blue-300" style={{ background: "#1e3a5f" }}>R</div>
          <span className="font-medium text-sm text-gray-200">Recon3D</span>
          <span className="text-[10px] px-1.5 py-0.5 rounded text-gray-500" style={{ background: "#1f2937" }}>
            {edgeMode ? "edge" : "desktop"}
          </span>
          <div className="flex-1 flex gap-1 items-center">
            {STAGES.map((s, i) => {
              const active = running && i === stageIdx % STAGES.length;
              const done = running && i < stageIdx % STAGES.length;
              return (
                <div key={s.id} className="flex items-center gap-1">
                  {i > 0 && <div className="w-2 h-px bg-[#1f2937]" />}
                  <div
                    className="px-2 py-0.5 rounded text-[9px]"
                    style={{
                      background: active ? `${s.c}22` : done ? "#1f2937" : "#111827",
                      color: active ? s.c : done ? "#374151" : "#1f2937",
                      border: active ? `1px solid ${s.c}44` : "1px solid transparent",
                      fontWeight: active ? 600 : 400,
                    }}
                  >
                    {s.label}
                  </div>
                </div>
              );
            })}
          </div>
          <button
            type="button"
            onClick={toggleStart}
            className="text-[11px] px-3 py-1 rounded font-medium"
            style={{
              background: running ? "#7f1d1d" : "#1d4ed8",
              color: running ? "#fca5a5" : "#bfdbfe",
            }}
          >
            {running ? "⏹ Stop" : "▶ Start"}
          </button>
          <button
            type="button"
            className="text-[11px] px-3 py-1 rounded border border-[#374151] text-gray-300"
            style={{ background: show3d ? "#1e3a5f" : "#111827" }}
            onClick={() => setShow3d(!show3d)}
          >
            ⬡ 3D
          </button>
          <button
            type="button"
            className="text-[11px] px-3 py-1 rounded border border-[#4c1d95] text-violet-300"
            style={{ background: "#2e1065" }}
            disabled={!meshId}
            onClick={() => meshId && pushBlender(meshId)}
          >
            → Blender
          </button>
        </div>

        <div className={`grid min-h-[480px] ${show3d ? "grid-cols-[180px_1fr_280px_220px]" : "grid-cols-[180px_1fr_220px]"}`}>
          {/* Left */}
          <div className="p-3 flex flex-col gap-4 overflow-y-auto border-r border-[#1f2937]" style={{ background: "#060e1f" }}>
            <div>
              <div className="text-[9px] uppercase tracking-wider text-[#4b5563] mb-2">Connections</div>
              {connections.map((c) => (
                <div key={c.name} className="flex items-center gap-2 py-1 border-b border-[#111827] text-[10px]">
                  <span className="w-1.5 h-1.5 rounded-full shrink-0" style={{ background: c.status === "connected" ? "#22c55e" : "#4b5563" }} />
                  <span className="flex-1 text-gray-400">{c.name}</span>
                  <span style={{ color: c.status === "connected" ? "#22c55e" : "#4b5563" }}>{c.status}</span>
                </div>
              ))}
            </div>
            <div>
              <div className="text-[9px] uppercase tracking-wider text-[#4b5563] mb-2">Metrics</div>
              {running ? (
                <div className="grid gap-1">
                  <MetricCard label="FPS" val={fps.toFixed(1)} unit="fps" color="#3b82f6" />
                  <MetricCard label="Detect" val={String(Math.round(detMs))} unit="ms" color="#06b6d4" />
                  <MetricCard label="Segment" val={String(Math.round(segMs))} unit="ms" color="#f59e0b" />
                  <MetricCard label="Recon" val={String(Math.round(reconMs))} unit="ms" color="#8b5cf6" />
                  <MetricCard label="Mask IoU" val={iou.toFixed(2)} color="#f97316" />
                </div>
              ) : (
                <div className="text-[11px] text-[#374151] text-center py-2">Not running</div>
              )}
            </div>
            <div>
              <div className="text-[9px] uppercase tracking-wider text-[#4b5563] mb-2">Counts</div>
              {[["Keyframes", keyframes, "#60a5fa"], ["Fragments", fragments, "#a78bfa"], ["Meshes", meshes.length, "#34d399"]].map(([l, v, c]) => (
                <div key={String(l)} className="flex justify-between py-1 border-b border-[#111827] text-[11px]">
                  <span className="text-gray-500">{l}</span>
                  <span style={{ color: c as string, fontWeight: 500 }}>{v as number}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Center */}
          <div className="flex flex-col bg-black">
            <div className="flex-1 relative flex items-center justify-center min-h-[320px]">
              <canvas ref={previewRef} width={480} height={270} className="max-w-full max-h-full" />
              <video ref={videoRef} className="hidden" muted playsInline />
              <canvas ref={canvasRef} className="hidden" />
              <div className="absolute top-2 left-2 text-[10px] px-2 py-0.5 rounded border border-[#1f2937] text-gray-400" style={{ background: "#000000bb" }}>
                Stage: <strong className="text-gray-200">{stage?.id ?? "idle"}</strong>
              </div>
              <div className="absolute top-2 right-2 flex items-center gap-1 text-[10px] text-green-500">
                <span className="w-1.5 h-1.5 rounded-full bg-green-500 animate-pulse" />
                {fps.toFixed(1)} fps
              </div>
            </div>
            <div className="h-36 border-t border-[#1f2937] flex flex-col" style={{ background: "#060e1f" }}>
              <div className="flex items-center px-2 py-1 border-b border-[#111827]">
                <span className="text-[9px] uppercase tracking-wider text-[#4b5563] flex-1">Pipeline log</span>
                <button type="button" className="text-[9px] text-red-400" onClick={() => setLogPaused(!logPaused)}>
                  {logPaused ? "▶ resume" : "⏸ pause"}
                </button>
              </div>
              <div className="flex-1 overflow-y-auto font-mono text-[9px] leading-relaxed px-2 py-1">
                {logs.map((l, i) => (
                  <div key={i} className="flex gap-2">
                    <span className="text-[#374151] shrink-0">{l.time}</span>
                    <span className="shrink-0 w-8" style={{ color: l.level === "ERROR" ? "#ef4444" : l.level === "WARN" ? "#f59e0b" : "#22c55e" }}>{l.level}</span>
                    <span className="text-gray-400">{l.message}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {show3d && (
            <div className="min-h-[320px]">
              <MeshViewport />
            </div>
          )}

          {/* Right */}
          <div className="flex flex-col border-l border-[#1f2937]" style={{ background: "#060e1f" }}>
            <div className="p-3 border-b border-[#1f2937]">
              <div className="text-[9px] uppercase tracking-wider text-[#4b5563] mb-2">Detections</div>
              {detections.length === 0 ? (
                <div className="text-[11px] text-[#374151]">{connected ? "Waiting…" : "Start pipeline"}</div>
              ) : (
                detections.map((d, i) => (
                  <button
                    key={i}
                    type="button"
                    onClick={() => selectDet(i)}
                    className="w-full flex items-center gap-2 p-1.5 rounded mb-1 text-left text-[11px] border"
                    style={{
                      background: d.selected ? "#1e1b4b" : "#111827",
                      borderColor: d.selected ? "#4f46e5" : "#1f2937",
                    }}
                  >
                    <span className="w-1.5 h-1.5 rounded-full" style={{ background: d.selected ? "#818cf8" : "#374151" }} />
                    <span className="flex-1 text-gray-200">{d.cls}</span>
                    <span className="text-gray-500">{Math.round(d.conf * 100)}%</span>
                  </button>
                ))
              )}
            </div>
            <div className="flex-1 p-3 overflow-y-auto">
              <div className="flex justify-between items-center mb-2">
                <span className="text-[9px] uppercase tracking-wider text-[#4b5563]">Meshes</span>
                <button type="button" className="text-[9px] text-violet-400" onClick={() => { setStageIdx(3); reconstruct(); }}>
                  Recon
                </button>
              </div>
              {meshes.length === 0 ? (
                <div className="text-[11px] text-[#374151] text-center py-2">No meshes yet</div>
              ) : (
                meshes.map((m) => (
                  <div key={m.id} className="rounded-lg p-2 mb-2 border border-[#1f2937]" style={{ background: "#111827" }}>
                    <div className="text-[10px] text-gray-500 mb-1">{m.ts} · {m.id}</div>
                    <div className="text-[10px] mb-2">
                      <span className="text-emerald-400">{m.verts.toLocaleString()} v</span>
                      <span className="text-gray-600 mx-1">·</span>
                      <span className="text-blue-400">{m.faces.toLocaleString()} f</span>
                    </div>
                    <div className="flex gap-1">
                      <a href={`/api/export/${m.id}`} className="flex-1 text-center text-[9px] py-1 rounded border border-gray-600 text-gray-400">↓ GLB</a>
                      <button type="button" className="flex-1 text-[9px] py-1 rounded border border-[#4c1d95] text-violet-300" style={{ background: "#2e1065" }} onClick={() => pushBlender(m.id)}>→ Blender</button>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
      <p className="text-[10px] text-gray-600 mt-2 text-center">
        Static mockup:{" "}
        <a href="/dashboards/recon3d_dashboard_preview.html" className="text-blue-500 underline" target="_blank" rel="noreferrer">
          recon3d_dashboard_preview.html
        </a>
      </p>
    </div>
  );
}
