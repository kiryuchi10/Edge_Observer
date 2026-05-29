import { useCallback, useEffect, useRef, useState } from "react";
import {
  Box,
  Camera,
  Crosshair,
  Hand,
  MousePointer2,
  Move,
  RotateCcw,
  ScanFace,
  Save,
  ZoomIn,
} from "lucide-react";
import {
  DEMO_FACE_POINTS,
  DEMO_FACE_POLYGONS,
  FACE_OVERLAY_DEFAULTS,
  type FaceMeshPoint,
} from "../config/faceMeshConfig";
import { useSelectablePolygons } from "../hooks/useSelectablePolygons";
import { useMeshTransform } from "../hooks/useMeshTransform";
import { usePipelineStore } from "../store/pipelineStore";
import {
  buildFaceMeshAndOpenBlender,
  buildFaceMeshFromSelection,
  detectFaceRoi,
  fitFaceLandmarks,
  fullUrl,
} from "../api/client";
import ReconstructionLoadingOverlay from "./ReconstructionLoadingOverlay";
import StitchMultiViewPanel from "./StitchMultiViewPanel";

const ANCHOR_SEQUENCE = ["left_eye", "right_eye", "nose", "mouth"] as const;
const ANCHOR_LABELS: Record<(typeof ANCHOR_SEQUENCE)[number], string> = {
  left_eye: "왼쪽 눈",
  right_eye: "오른쪽 눈",
  nose: "코",
  mouth: "입",
};

type InteractionMode = "select" | "drag" | "landmarks" | "roi";

function drawOverlay(args: {
  canvas: HTMLCanvasElement;
  landmarks: FaceMeshPoint[];
  selectedIds: string[];
  hoveredId: string | null;
  showPoints: boolean;
  showLabels: boolean;
  showFill: boolean;
  roiBbox?: { x: number; y: number; w: number; h: number } | null;
  anchorClicks?: Record<string, { x: number; y: number }>;
}) {
  const { canvas, landmarks, selectedIds, hoveredId, showPoints, showLabels, showFill, roiBbox, anchorClicks } =
    args;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const width = canvas.width;
  const height = canvas.height;
  ctx.clearRect(0, 0, width, height);

  if (roiBbox) {
    ctx.strokeStyle = "#a78bfa";
    ctx.lineWidth = 2;
    ctx.setLineDash([6, 4]);
    ctx.strokeRect(roiBbox.x * width, roiBbox.y * height, roiBbox.w * width, roiBbox.h * height);
    ctx.setLineDash([]);
  }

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

  if (anchorClicks) {
    for (const [key, pt] of Object.entries(anchorClicks)) {
      ctx.beginPath();
      ctx.arc(pt.x * width, pt.y * height, 8, 0, Math.PI * 2);
      ctx.fillStyle = "#f472b6";
      ctx.fill();
      ctx.fillStyle = "#fff";
      ctx.font = "10px sans-serif";
      ctx.fillText(key[0].toUpperCase(), pt.x * width - 3, pt.y * height + 3);
    }
  }
}

export default function FaceMeshVideoOverlay() {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const roiCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const [streamActive, setStreamActive] = useState(false);
  const [showPoints, setShowPoints] = useState(FACE_OVERLAY_DEFAULTS.showPoints);
  const [showLabels, setShowLabels] = useState(FACE_OVERLAY_DEFAULTS.showLabels);
  const [showFill, setShowFill] = useState(FACE_OVERLAY_DEFAULTS.showFill);
  const [selectable, setSelectable] = useState(FACE_OVERLAY_DEFAULTS.selectable);
  const [baseLandmarks, setBaseLandmarks] = useState<FaceMeshPoint[]>(DEMO_FACE_POINTS);
  const meshTransform = useMeshTransform();
  const landmarks = meshTransform.apply(baseLandmarks);
  const [mode, setMode] = useState<InteractionMode>("select");
  const [building, setBuilding] = useState(false);
  const [refineInBlender, setRefineInBlender] = useState(true);
  const [roiBbox, setRoiBbox] = useState<{ x: number; y: number; w: number; h: number } | null>(null);
  const [roiZoom, setRoiZoom] = useState(true);
  const [anchorStep, setAnchorStep] = useState(0);
  const [anchorClicks, setAnchorClicks] = useState<Record<string, { x: number; y: number }>>({});
  const [fitting, setFitting] = useState(false);
  const {
    addLog,
    projectId,
    videoId,
    setProjectId,
    setLastObjectId,
    setMeshUrl,
    setDownloadUrls,
    setFaceMeshRegionLabels,
    setMetrics,
    status,
    progress,
    setStatus,
    setProgress,
    loadingOverlayOpen,
    setLoadingOverlayOpen,
  } = usePipelineStore();
  const selection = useSelectablePolygons();

  const displayLandmarks = landmarks;

  const captureFrameB64 = useCallback((): string | null => {
    const video = videoRef.current;
    if (!video || video.readyState < 2) return null;
    const c = document.createElement("canvas");
    c.width = video.videoWidth || 640;
    c.height = video.videoHeight || 480;
    const ctx = c.getContext("2d");
    if (!ctx) return null;
    ctx.drawImage(video, 0, 0, c.width, c.height);
    return c.toDataURL("image/jpeg", 0.85);
  }, []);

  async function runAutoFit() {
    const keys = Object.keys(anchorClicks);
    if (keys.length < 2) {
      addLog("랜드마크 모드: 눈·코·입을 순서대로 클릭하세요.", "warning");
      return;
    }
    try {
      setFitting(true);
      setStatus("modeling");
      setProgress(15);
      const r = await fitFaceLandmarks({ landmarks: DEMO_FACE_POINTS, anchors: anchorClicks });
      setBaseLandmarks(r.landmarks);
      meshTransform.reset();
      addLog("얼굴 랜드마크 자동 피팅 완료.");
      setProgress(40);
      const frame = captureFrameB64();
      const roi = await detectFaceRoi({
        image_b64: frame ?? undefined,
        landmarks: r.landmarks,
      });
      setRoiBbox(roi.bbox);
      addLog(`ROI 검출 (${roi.method})`);
      setProgress(55);
    } catch (e: unknown) {
      addLog(e instanceof Error ? e.message : "Fit failed", "error");
      setStatus("error");
    } finally {
      setFitting(false);
    }
  }

  async function runRoiDetect() {
    try {
      const frame = captureFrameB64();
      const roi = await detectFaceRoi({
        image_b64: frame ?? undefined,
        landmarks: displayLandmarks,
      });
      setRoiBbox(roi.bbox);
      addLog(`세그멘테이션 ROI: ${roi.method}`);
    } catch (e: unknown) {
      addLog(e instanceof Error ? e.message : "ROI failed", "error");
    }
  }

  async function buildMesh(saveTrainingSample: boolean) {
    if (!selection.selectedPolygonIds.length) {
      addLog("먼저 얼굴 영역(코·눈·볼·입)을 선택하세요.", "warning");
      return;
    }
    try {
      setBuilding(true);
      setLoadingOverlayOpen(true);
      setStatus("reconstructing");
      setProgress(60);
      addLog(`3D 메시 생성 중 (${selection.selectedPolygonIds.length} regions)…`);
      const r = await buildFaceMeshFromSelection({
        landmarks: displayLandmarks,
        polygons: DEMO_FACE_POLYGONS,
        selectedPolygonIds: selection.selectedPolygonIds,
        projectId,
        videoId,
        saveTrainingSample,
        refineInBlender,
        exportFormat: "glb",
      });
      setProgress(90);
      setProjectId(r.project_id);
      setLastObjectId(r.object_id);
      setDownloadUrls(r.files);
      setFaceMeshRegionLabels(r.region_labels ?? null);
      const preview = r.files.obj || r.files.glb || r.files.stl;
      setMeshUrl(fullUrl(preview));
      setMetrics({
        vertex_count: r.metrics.vertex_count,
        triangle_count: r.metrics.triangle_count,
        face_regions: r.built_regions.length,
      });
      setProgress(100);
      setStatus("complete");
      addLog(`Face mesh: ${r.built_regions.join(", ")}`);
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } }; message?: string };
      addLog(typeof err.response?.data?.detail === "string" ? err.response.data.detail : err.message || "Build failed", "error");
      setStatus("error");
    } finally {
      setBuilding(false);
      setLoadingOverlayOpen(false);
    }
  }

  async function buildAndOpenBlender() {
    if (!selection.selectedPolygonIds.length) {
      addLog("Select face regions first.", "warning");
      return;
    }
    try {
      setBuilding(true);
      setLoadingOverlayOpen(true);
      setStatus("modeling");
      addLog("Build face mesh → Blender refine → open Blender…");
      const r = await buildFaceMeshAndOpenBlender({
        landmarks: displayLandmarks,
        polygons: DEMO_FACE_POLYGONS,
        selectedPolygonIds: selection.selectedPolygonIds,
        projectId,
        videoId,
        refineInBlender: true,
      });
      setProjectId(r.project_id);
      setLastObjectId(r.object_id);
      setDownloadUrls(r.files);
      setFaceMeshRegionLabels(r.region_labels ?? null);
      setMeshUrl(fullUrl(r.files.obj || r.files.glb || r.files.stl));
      setStatus("complete");
      setProgress(100);
      const open = r.blender_open as { status?: string; message?: string } | undefined;
      if (open?.status === "success") addLog(open.message || "Blender opened");
      else addLog(open?.message || "Blender open skipped", "warning");
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } }; message?: string };
      addLog(typeof err.response?.data?.detail === "string" ? err.response.data.detail : err.message || "Failed", "error");
      setStatus("error");
    } finally {
      setBuilding(false);
      setLoadingOverlayOpen(false);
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
      addLog("웹캠 시작.");
    } catch {
      addLog("웹캠 접근 실패.", "error");
    }
  }

  function stopCamera() {
    const stream = videoRef.current?.srcObject as MediaStream | null;
    stream?.getTracks().forEach((t) => t.stop());
    if (videoRef.current) videoRef.current.srcObject = null;
    setStreamActive(false);
  }

  function syncCanvasSize() {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas) return;
    const rect = video.getBoundingClientRect();
    canvas.width = Math.max(1, Math.round(rect.width));
    canvas.height = Math.max(1, Math.round(rect.height));
  }

  function normFromEvent(event: React.PointerEvent<HTMLCanvasElement>) {
    const canvas = canvasRef.current;
    if (!canvas) return null;
    const rect = canvas.getBoundingClientRect();
    return {
      nx: (event.clientX - rect.left) / rect.width,
      ny: (event.clientY - rect.top) / rect.height,
      px: (event.clientX - rect.left) * (canvas.width / rect.width),
      py: (event.clientY - rect.top) * (canvas.height / rect.height),
    };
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
          landmarks: displayLandmarks,
          selectedIds: selection.selectedPolygonIds,
          hoveredId: selection.hoveredPolygonId,
          showPoints,
          showLabels,
          showFill,
          roiBbox: mode === "roi" ? roiBbox : null,
          anchorClicks: mode === "landmarks" ? anchorClicks : undefined,
        });
      }
      raf = requestAnimationFrame(render);
    };
    render();
    return () => cancelAnimationFrame(raf);
  }, [
    displayLandmarks,
    selection.selectedPolygonIds,
    selection.hoveredPolygonId,
    showPoints,
    showLabels,
    showFill,
    roiBbox,
    mode,
    anchorClicks,
  ]);

  function handlePointerMove(event: React.PointerEvent<HTMLCanvasElement>) {
    const n = normFromEvent(event);
    if (!n) return;
    if (mode === "drag" && meshTransform.dragging) {
      meshTransform.moveDrag(n.nx, n.ny);
      return;
    }
    if (mode !== "select" || !selectable) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const hit = selection.hitTest({
      point: { x: n.px, y: n.py },
      landmarks: displayLandmarks,
      polygons: DEMO_FACE_POLYGONS,
      width: canvas.width,
      height: canvas.height,
    });
    selection.setHoveredPolygonId(hit?.id ?? null);
  }

  function handlePointerDown(event: React.PointerEvent<HTMLCanvasElement>) {
    const n = normFromEvent(event);
    if (!n) return;

    if (mode === "drag") {
      meshTransform.startDrag(n.nx, n.ny);
      return;
    }

    if (mode === "landmarks") {
      const key = ANCHOR_SEQUENCE[anchorStep];
      if (!key) return;
      setAnchorClicks((prev) => ({ ...prev, [key]: { x: n.nx, y: n.ny } }));
      addLog(`${ANCHOR_LABELS[key]} 지정`);
      const next = anchorStep + 1;
      setAnchorStep(next);
      if (next >= ANCHOR_SEQUENCE.length) {
        setTimeout(() => runAutoFit(), 100);
      }
      return;
    }

    if (mode === "roi") {
      void runRoiDetect();
      return;
    }

    if (!selectable) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const hit = selection.hitTest({
      point: { x: n.px, y: n.py },
      landmarks: displayLandmarks,
      polygons: DEMO_FACE_POLYGONS,
      width: canvas.width,
      height: canvas.height,
    });
    if (hit) {
      selection.togglePolygon(hit.id, !event.shiftKey);
      addLog(`선택: ${hit.label}`);
    }
  }

  function handlePointerUp() {
    if (mode === "drag") meshTransform.endDrag();
  }

  useEffect(() => {
    if (!roiZoom || !roiBbox) return;
    const video = videoRef.current;
    const rc = roiCanvasRef.current;
    if (!video || !rc || video.readyState < 2) return;
    const vw = video.videoWidth;
    const vh = video.videoHeight;
    const x0 = Math.floor(roiBbox.x * vw);
    const y0 = Math.floor(roiBbox.y * vh);
    const sw = Math.max(1, Math.floor(roiBbox.w * vw));
    const sh = Math.max(1, Math.floor(roiBbox.h * vh));
    rc.width = 140;
    rc.height = 140;
    const ctx = rc.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, x0, y0, sw, sh, 0, 0, 140, 140);
  }, [roiZoom, roiBbox, displayLandmarks]);

  return (
    <>
      <ReconstructionLoadingOverlay status={status} progress={progress} visible={loadingOverlayOpen} />
      <div className="rounded-2xl border border-slate-700 bg-slate-900 p-4">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-xl font-bold text-white">
              <ScanFace size={22} className="text-blue-400" /> Face Mesh Overlay
            </h2>
            <p className="text-sm text-slate-400">
              드래그로 메시 이동 · 눈/코/입 클릭 자동 피팅 · ROI 줌 · 2D→3D 멀티플롯
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {!streamActive ? (
              <button type="button" onClick={startCamera} className="rounded-xl bg-blue-600 px-4 py-2 text-white">
                <Camera size={16} className="mr-1 inline" /> Start
              </button>
            ) : (
              <button type="button" onClick={stopCamera} className="rounded-xl bg-slate-700 px-4 py-2 text-white">
                Stop
              </button>
            )}
            <button type="button" onClick={selection.clearSelection} className="rounded-xl bg-slate-800 px-4 py-2 text-slate-200">
              <RotateCcw size={16} className="mr-1 inline" /> Clear
            </button>
          </div>
        </div>

        <div className="mb-3 flex flex-wrap gap-2">
          {(
            [
              ["select", "Select", MousePointer2],
              ["drag", "Move mesh", Hand],
              ["landmarks", "Eyes/nose/mouth", Crosshair],
              ["roi", "ROI / segment", ZoomIn],
            ] as const
          ).map(([m, label, Icon]) => (
            <button
              key={m}
              type="button"
              onClick={() => {
                setMode(m);
                if (m === "landmarks") {
                  setAnchorStep(0);
                  setAnchorClicks({});
                }
              }}
              className={`flex items-center gap-1 rounded-lg px-3 py-1.5 text-sm ${
                mode === m ? "bg-blue-600 text-white" : "bg-slate-800 text-slate-300"
              }`}
            >
              <Icon size={14} /> {label}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 gap-4 xl:grid-cols-[1fr_320px]">
          <div className="relative overflow-hidden rounded-2xl border border-slate-700 bg-black">
            <video ref={videoRef} autoPlay playsInline muted className="block aspect-video w-full object-cover" />
            <canvas
              ref={canvasRef}
              className={`absolute inset-0 h-full w-full ${
                mode === "select" && !selectable ? "pointer-events-none" : "cursor-crosshair"
              }`}
              onPointerMove={handlePointerMove}
              onPointerDown={handlePointerDown}
              onPointerUp={handlePointerUp}
              onPointerLeave={handlePointerUp}
            />
            <div className="absolute left-3 top-3 max-w-xs rounded-lg bg-slate-950/85 px-3 py-2 text-xs text-slate-300">
              {mode === "drag" && <Move size={14} className="mr-1 inline" />}
              {mode === "landmarks" && anchorStep < ANCHOR_SEQUENCE.length
                ? `클릭: ${ANCHOR_LABELS[ANCHOR_SEQUENCE[anchorStep]]}`
                : mode === "drag"
                  ? "메시를 드래그해 위치·크기 조정 (슬라이더 사용)"
                  : "폴리곤 클릭 선택 · Shift 단일 선택"}
            </div>
            {roiZoom && roiBbox ? (
              <canvas
                ref={roiCanvasRef}
                className="pointer-events-none absolute bottom-3 right-3 rounded-xl border-2 border-violet-500 bg-black shadow-lg"
                width={140}
                height={140}
              />
            ) : null}
          </div>

          <aside className="space-y-3 rounded-2xl border border-slate-700 bg-slate-950 p-4">
            <h3 className="font-semibold text-white">Mesh fit</h3>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <label className="text-slate-400">
                X
                <input
                  type="range"
                  min={-0.2}
                  max={0.2}
                  step={0.005}
                  value={meshTransform.transform.offsetX}
                  onChange={(e) => meshTransform.patch({ offsetX: Number(e.target.value) })}
                  className="block w-full"
                />
              </label>
              <label className="text-slate-400">
                Y
                <input
                  type="range"
                  min={-0.2}
                  max={0.2}
                  step={0.005}
                  value={meshTransform.transform.offsetY}
                  onChange={(e) => meshTransform.patch({ offsetY: Number(e.target.value) })}
                  className="block w-full"
                />
              </label>
              <label className="text-slate-400">
                Scale
                <input
                  type="range"
                  min={0.6}
                  max={1.5}
                  step={0.02}
                  value={meshTransform.transform.scale}
                  onChange={(e) => meshTransform.patch({ scale: Number(e.target.value) })}
                  className="block w-full"
                />
              </label>
              <label className="text-slate-400">
                Rotate°
                <input
                  type="range"
                  min={-25}
                  max={25}
                  step={1}
                  value={meshTransform.transform.rotation}
                  onChange={(e) => meshTransform.patch({ rotation: Number(e.target.value) })}
                  className="block w-full"
                />
              </label>
            </div>
            <button type="button" onClick={() => meshTransform.reset()} className="w-full rounded-lg bg-slate-800 py-1.5 text-xs text-slate-300">
              Reset transform
            </button>

            <label className="flex items-center justify-between text-sm text-slate-300">
              ROI zoom preview
              <input type="checkbox" checked={roiZoom} onChange={(e) => setRoiZoom(e.target.checked)} />
            </label>
            <label className="flex items-center justify-between text-sm text-slate-300">
              Selectable polygons
              <input type="checkbox" checked={selectable} onChange={(e) => setSelectable(e.target.checked)} />
            </label>
            <label className="flex items-center justify-between text-sm text-slate-300">
              Refine in Blender
              <input type="checkbox" checked={refineInBlender} onChange={(e) => setRefineInBlender(e.target.checked)} />
            </label>

            <div className="rounded-xl bg-slate-900 p-3 text-sm text-slate-300">
              <p className="mb-1 font-semibold text-white">Selected</p>
              {selection.selectedPolygonIds.length ? (
                <ul className="list-disc pl-5 text-xs">
                  {selection.selectedPolygonIds.map((id) => (
                    <li key={id}>{id}</li>
                  ))}
                </ul>
              ) : (
                <p className="text-slate-500">None</p>
              )}
            </div>

            <button
              type="button"
              disabled={building || !selection.selectedPolygonIds.length}
              onClick={() => buildMesh(false)}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-blue-600 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
            >
              <Box size={16} /> {building ? "Building…" : "Build 3D mesh"}
            </button>
            <button
              type="button"
              disabled={building || !selection.selectedPolygonIds.length}
              onClick={() => buildMesh(true)}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-700 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
            >
              <Save size={16} /> Build + training sample
            </button>
            <button
              type="button"
              disabled={building || !selection.selectedPolygonIds.length}
              onClick={buildAndOpenBlender}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-orange-600 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
            >
              <Box size={16} /> Build &amp; open in Blender
            </button>
          </aside>
        </div>

        <div className="mt-4">
          <StitchMultiViewPanel captureFrame={captureFrameB64} />
        </div>
      </div>
    </>
  );
}
