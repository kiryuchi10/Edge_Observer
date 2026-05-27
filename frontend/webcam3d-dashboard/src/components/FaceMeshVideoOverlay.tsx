import { useEffect, useRef, useState } from "react";
import { Box, Camera, MousePointer2, RotateCcw, ScanFace, Save } from "lucide-react";
import {
  DEMO_FACE_POINTS,
  DEMO_FACE_POLYGONS,
  FACE_OVERLAY_DEFAULTS,
  type FaceMeshPoint,
} from "../config/faceMeshConfig";
import { useSelectablePolygons } from "../hooks/useSelectablePolygons";
import { usePipelineStore } from "../store/pipelineStore";
import { buildFaceMeshFromSelection, fullUrl } from "../api/client";

function drawOverlay(args: {
  canvas: HTMLCanvasElement;
  landmarks: FaceMeshPoint[];
  selectedIds: string[];
  hoveredId: string | null;
  showPoints: boolean;
  showLabels: boolean;
  showFill: boolean;
}) {
  const { canvas, landmarks, selectedIds, hoveredId, showPoints, showLabels, showFill } = args;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const width = canvas.width;
  const height = canvas.height;
  ctx.clearRect(0, 0, width, height);

  for (const poly of DEMO_FACE_POLYGONS) {
    const pts = poly.indices.map((idx) => landmarks[idx]);
    if (pts.length < 3) continue;
    const isSelected = selectedIds.includes(poly.id);
    const isHovered = hoveredId === poly.id;

    ctx.beginPath();
    pts.forEach((p, i) => {
      const x = p.x * width;
      const y = p.y * height;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.closePath();

    if (showFill) {
      ctx.fillStyle = isSelected
        ? "rgba(59, 130, 246, 0.38)"
        : isHovered
          ? "rgba(245, 158, 11, 0.32)"
          : "rgba(16, 185, 129, 0.10)";
      ctx.fill();
    }

    ctx.lineWidth = isSelected || isHovered ? 3 : FACE_OVERLAY_DEFAULTS.lineWidth;
    ctx.strokeStyle = isSelected ? "#60a5fa" : isHovered ? "#f59e0b" : "#22c55e";
    ctx.stroke();

    if (showLabels) {
      const cx = pts.reduce((sum, p) => sum + p.x * width, 0) / pts.length;
      const cy = pts.reduce((sum, p) => sum + p.y * height, 0) / pts.length;
      ctx.font = "12px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas";
      ctx.fillStyle = "rgba(15, 23, 42, 0.88)";
      ctx.fillRect(cx - 32, cy - 10, 64, 18);
      ctx.fillStyle = "#e5e7eb";
      ctx.textAlign = "center";
      ctx.fillText(poly.id.split("-")[0], cx, cy + 3);
    }
  }

  if (showPoints) {
    for (const p of landmarks) {
      ctx.beginPath();
      ctx.arc(p.x * width, p.y * height, FACE_OVERLAY_DEFAULTS.pointRadius, 0, Math.PI * 2);
      ctx.fillStyle = "#fb923c";
      ctx.fill();
    }
  }
}

export default function FaceMeshVideoOverlay() {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [streamActive, setStreamActive] = useState(false);
  const [showPoints, setShowPoints] = useState(FACE_OVERLAY_DEFAULTS.showPoints);
  const [showLabels, setShowLabels] = useState(FACE_OVERLAY_DEFAULTS.showLabels);
  const [showFill, setShowFill] = useState(FACE_OVERLAY_DEFAULTS.showFill);
  const [selectable, setSelectable] = useState(FACE_OVERLAY_DEFAULTS.selectable);
  const [landmarks] = useState(DEMO_FACE_POINTS);
  const [building, setBuilding] = useState(false);
  const [refineInBlender, setRefineInBlender] = useState(true);
  const [lastObjectId, setLastObjectId] = useState<string | null>(null);
  const { addLog, projectId, videoId, setProjectId, setMeshUrl, setDownloadUrls, setMetrics, setStatus } = usePipelineStore();
  const selection = useSelectablePolygons();

  async function buildMesh(saveTrainingSample: boolean) {
    if (!selection.selectedPolygonIds.length) {
      addLog("Select face regions first (nose, eyes, cheeks, mouth…).", "warning");
      return;
    }
    try {
      setBuilding(true);
      setStatus("modeling");
      addLog(`Building 3D mesh from ${selection.selectedPolygonIds.length} face region(s)…`);
      const r = await buildFaceMeshFromSelection({
        landmarks,
        polygons: DEMO_FACE_POLYGONS,
        selectedPolygonIds: selection.selectedPolygonIds,
        projectId,
        videoId,
        saveTrainingSample,
        refineInBlender,
        exportFormat: "glb",
      });
      setProjectId(r.project_id);
      setLastObjectId(r.object_id);
      setDownloadUrls(r.files);
      const preview = r.files.glb || r.files.obj || r.files.stl;
      setMeshUrl(fullUrl(preview));
      setMetrics({
        vertex_count: r.metrics.vertex_count,
        triangle_count: r.metrics.triangle_count,
        face_regions: r.built_regions.length,
      });
      setStatus("complete");
      addLog(`Face mesh built: ${r.built_regions.join(", ")}`);
      if (r.training_sample_id) {
        addLog(`Training sample saved: ${r.training_sample_id}`);
      }
      if (r.blender?.status === "success") {
        addLog("Blender refine complete (GLB exported).");
      } else if (refineInBlender && r.blender?.status === "skipped") {
        addLog(r.blender.message || "Blender not found — Open3D OBJ only.", "warning");
      } else if (refineInBlender && r.blender?.status === "error") {
        addLog(r.blender.message || "Blender refine failed", "error");
      }
    } catch (e: any) {
      const detail = e?.response?.data?.detail;
      const isNetwork = !e?.response && (e?.code === "ERR_NETWORK" || e?.message?.includes("Network"));
      const msg = isNetwork
        ? "Backend :8010 offline. In repo root run: .\\scripts\\start_webcam3d_demo.ps1"
        : typeof detail === "string"
          ? detail
          : e?.message || "Face mesh build failed";
      addLog(msg, "error");
      setStatus("error");
    } finally {
      setBuilding(false);
    }
  }

  async function startCamera() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: false,
      });
      if (videoRef.current) videoRef.current.srcObject = stream;
      setStreamActive(true);
      addLog("Face mesh overlay camera started.");
    } catch (error) {
      console.error(error);
      addLog("Could not access webcam for face mesh overlay.", "error");
    }
  }

  function stopCamera() {
    const stream = videoRef.current?.srcObject as MediaStream | null;
    stream?.getTracks().forEach((track) => track.stop());
    if (videoRef.current) videoRef.current.srcObject = null;
    setStreamActive(false);
    addLog("Face mesh overlay camera stopped.");
  }

  function syncCanvasSize() {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas) return;
    const rect = video.getBoundingClientRect();
    canvas.width = Math.max(1, Math.round(rect.width));
    canvas.height = Math.max(1, Math.round(rect.height));
  }

  useEffect(() => {
    syncCanvasSize();
    const handler = () => syncCanvasSize();
    window.addEventListener("resize", handler);
    return () => window.removeEventListener("resize", handler);
  }, []);

  useEffect(() => {
    let raf = 0;
    const render = () => {
      syncCanvasSize();
      const canvas = canvasRef.current;
      if (canvas) {
        drawOverlay({
          canvas,
          landmarks,
          selectedIds: selection.selectedPolygonIds,
          hoveredId: selection.hoveredPolygonId,
          showPoints,
          showLabels,
          showFill,
        });
      }
      raf = requestAnimationFrame(render);
    };
    render();
    return () => cancelAnimationFrame(raf);
  }, [landmarks, selection.selectedPolygonIds, selection.hoveredPolygonId, showPoints, showLabels, showFill]);

  function canvasPointFromEvent(event: React.PointerEvent<HTMLCanvasElement>) {
    const canvas = canvasRef.current;
    if (!canvas) return null;
    const rect = canvas.getBoundingClientRect();
    return {
      x: (event.clientX - rect.left) * (canvas.width / rect.width),
      y: (event.clientY - rect.top) * (canvas.height / rect.height),
    };
  }

  function handlePointerMove(event: React.PointerEvent<HTMLCanvasElement>) {
    if (!selectable) return;
    const point = canvasPointFromEvent(event);
    const canvas = canvasRef.current;
    if (!point || !canvas) return;
    const hit = selection.hitTest({
      point,
      landmarks,
      polygons: DEMO_FACE_POLYGONS,
      width: canvas.width,
      height: canvas.height,
    });
    selection.setHoveredPolygonId(hit?.id ?? null);
  }

  function handlePointerDown(event: React.PointerEvent<HTMLCanvasElement>) {
    if (!selectable) return;
    const point = canvasPointFromEvent(event);
    const canvas = canvasRef.current;
    if (!point || !canvas) return;
    const hit = selection.hitTest({
      point,
      landmarks,
      polygons: DEMO_FACE_POLYGONS,
      width: canvas.width,
      height: canvas.height,
    });
    if (hit) {
      selection.togglePolygon(hit.id, !event.shiftKey);
      addLog(`Selected face polygon: ${hit.label}`);
    }
  }

  return (
    <div className="rounded-2xl border border-slate-700 bg-slate-900 p-4">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="flex items-center gap-2 text-xl font-bold text-white">
            <ScanFace size={22} className="text-blue-400" /> Face Mesh Overlay
          </h2>
          <p className="text-sm text-slate-400">
            Draw mesh faces over live video. Click polygons to select/highlight regions.
          </p>
        </div>
        <div className="flex gap-2">
          {!streamActive ? (
            <button onClick={startCamera} className="rounded-xl bg-blue-600 px-4 py-2 text-white hover:bg-blue-500">
              <Camera size={16} className="mr-1 inline" /> Start camera
            </button>
          ) : (
            <button onClick={stopCamera} className="rounded-xl bg-slate-700 px-4 py-2 text-white hover:bg-slate-600">
              Stop
            </button>
          )}
          <button onClick={selection.clearSelection} className="rounded-xl bg-slate-800 px-4 py-2 text-slate-200 hover:bg-slate-700">
            <RotateCcw size={16} className="mr-1 inline" /> Clear
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[1fr_320px]">
        <div className="relative overflow-hidden rounded-2xl border border-slate-700 bg-black">
          <video ref={videoRef} autoPlay playsInline muted className="block aspect-video w-full object-cover" />
          <canvas
            ref={canvasRef}
            className={`absolute inset-0 h-full w-full ${selectable ? "cursor-crosshair" : "pointer-events-none"}`}
            onPointerMove={handlePointerMove}
            onPointerDown={handlePointerDown}
          />
          <div className="absolute left-3 top-3 rounded-lg bg-slate-950/80 px-3 py-2 text-xs text-slate-300">
            <MousePointer2 size={14} className="mr-1 inline" /> Click a face polygon. Shift-click for single focus.
          </div>
        </div>

        <aside className="space-y-3 rounded-2xl border border-slate-700 bg-slate-950 p-4">
          <h3 className="font-semibold text-white">Overlay controls</h3>
          <label className="flex items-center justify-between gap-3 text-sm text-slate-300">
            Selectable polygons
            <input type="checkbox" checked={selectable} onChange={(e) => setSelectable(e.target.checked)} />
          </label>
          <label className="flex items-center justify-between gap-3 text-sm text-slate-300">
            Filled faces
            <input type="checkbox" checked={showFill} onChange={(e) => setShowFill(e.target.checked)} />
          </label>
          <label className="flex items-center justify-between gap-3 text-sm text-slate-300">
            Landmark points
            <input type="checkbox" checked={showPoints} onChange={(e) => setShowPoints(e.target.checked)} />
          </label>
          <label className="flex items-center justify-between gap-3 text-sm text-slate-300">
            Face labels
            <input type="checkbox" checked={showLabels} onChange={(e) => setShowLabels(e.target.checked)} />
          </label>

          <label className="flex items-center justify-between gap-3 text-sm text-slate-300">
            Refine in Blender (headless GLB)
            <input type="checkbox" checked={refineInBlender} onChange={(e) => setRefineInBlender(e.target.checked)} />
          </label>

          <div className="rounded-xl bg-slate-900 p-3 text-sm text-slate-300">
            <p className="mb-1 font-semibold text-white">Selected polygons</p>
            {selection.selectedPolygonIds.length ? (
              <ul className="list-disc pl-5">
                {selection.selectedPolygonIds.map((id) => <li key={id}>{id}</li>)}
              </ul>
            ) : (
              <p className="text-slate-500">None selected.</p>
            )}
          </div>

          <div className="space-y-2">
            <button
              disabled={building || !selection.selectedPolygonIds.length}
              onClick={() => buildMesh(false)}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Box size={16} /> {building ? "Building…" : "Build 3D mesh from selection"}
            </button>
            <button
              disabled={building || !selection.selectedPolygonIds.length}
              onClick={() => buildMesh(true)}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-600 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Save size={16} /> Build mesh + save training sample
            </button>
          </div>

          <div className="rounded-xl border border-blue-500/30 bg-blue-500/10 p-3 text-xs text-blue-100">
            Select regions → build 3D patches. Save samples to train auto face-mesh later (MediaPipe 468 landmarks next).
          </div>
        </aside>
      </div>
    </div>
  );
}
