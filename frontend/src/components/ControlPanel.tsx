import { useState } from "react";
import {
  extractFrames,
  fetchPipelineViews,
  formatApiError,
  fullUrl,
  meshZipUrl,
  reconstructMesh,
} from "../api/client";
import { usePipelineStore } from "../store/pipelineStore";

function minDelay(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export default function ControlPanel() {
  const {
    videoId,
    addLog,
    setStatus,
    setProgress,
    setMetrics,
    setMeshUrl,
    setDownloadUrls,
    downloadUrls,
    setLoadingOverlayOpen,
    setPipelineViewPanels,
  } = usePipelineStore();
  const [frameInterval, setFrameInterval] = useState(10);
  const [maxFrames, setMaxFrames] = useState(40);
  const [featureType, setFeatureType] = useState("SIFT");
  const [meshDepth, setMeshDepth] = useState(8);
  const [voxelSize, setVoxelSize] = useState(0.02);
  const [busy, setBusy] = useState(false);

  async function loadMultiViews(id: string) {
    setProgress(92);
    addLog("Generating multi-view plot (top / facade / bottom)…");
    try {
      const views = await fetchPipelineViews(id);
      setPipelineViewPanels(views.panels);
      addLog(`Views ready from ${views.source_frame || "frames"} (${views.frame_count} frames)`);
      setProgress(100);
    } catch (e: unknown) {
      addLog(`Multi-view plot skipped: ${formatApiError(e)}`, "warning");
      setProgress(100);
    }
  }

  async function runReconstructOnly() {
    if (!videoId) {
      alert("Upload/record video first");
      return;
    }
    const started = Date.now();
    setLoadingOverlayOpen(true);
    setBusy(true);
    setPipelineViewPanels(null);
    try {
      setStatus("reconstructing");
      setProgress(55);
      addLog("Step 3–4: SfM + Open3D mesh reconstruction…");
      const r = await reconstructMesh({ videoId, featureType, maxFrames, meshDepth, voxelSize });
      setMetrics({
        frame_count: r.frame_count,
        match_count: r.match_count,
        point_count: r.point_count,
        vertex_count: r.vertex_count,
        triangle_count: r.triangle_count,
      });
      setDownloadUrls(r.download_urls);
      setMeshUrl(fullUrl(r.download_urls.mesh_obj));
      setProgress(88);
      await loadMultiViews(videoId);
      setStatus("complete");
      addLog("Mesh reconstruction complete");
    } catch (e: unknown) {
      addLog(formatApiError(e), "error");
      setStatus("error");
      setProgress(0);
    } finally {
      const elapsed = Date.now() - started;
      if (elapsed < 600) await minDelay(600 - elapsed);
      setBusy(false);
    }
  }

  async function doExtract() {
    if (!videoId) {
      alert("Upload/record video first");
      return;
    }
    const started = Date.now();
    setLoadingOverlayOpen(true);
    setBusy(true);
    setPipelineViewPanels(null);
    setStatus("extracting");
    setProgress(5);
    addLog("Step 1–2: Extracting frames…");

    try {
      const r = await extractFrames(videoId, frameInterval, maxFrames);
      const frameCount = Math.max(2, Number(r.frame_count) || maxFrames);
      setMetrics({ frame_count: frameCount });
      setProgress(28);
      addLog(`Extracted ${frameCount} frames`);

      setStatus("reconstructing");
      setProgress(42);
      addLog("Step 3–4: Building 3D mesh from frames…");

      const mesh = await reconstructMesh({
        videoId,
        featureType,
        maxFrames: frameCount,
        meshDepth,
        voxelSize,
      });
      setMetrics({
        frame_count: mesh.frame_count,
        match_count: mesh.match_count,
        point_count: mesh.point_count,
        vertex_count: mesh.vertex_count,
        triangle_count: mesh.triangle_count,
      });
      setDownloadUrls(mesh.download_urls);
      setMeshUrl(fullUrl(mesh.download_urls.mesh_obj));
      setProgress(85);
      await loadMultiViews(videoId);
      setStatus("complete");
      addLog("Pipeline complete: frames + mesh + views");
    } catch (e: unknown) {
      addLog(formatApiError(e), "error");
      setStatus("error");
    } finally {
      const elapsed = Date.now() - started;
      if (elapsed < 800) await minDelay(800 - elapsed);
      setBusy(false);
    }
  }

  return (
    <section className="rounded-2xl border border-amber-800/40 bg-[#24170f] p-5 shadow-[0_8px_20px_rgba(245,158,11,0.12)]">
      <h2 className="mb-4 text-lg font-bold text-amber-100">Reconstruction Controls</h2>
      <p className="mb-3 text-xs text-amber-200/60">
        Extract → SfM → mesh → multi-view (top/facade/bottom). Progress reaches 100% when all steps finish.
      </p>
      <div className="space-y-3 text-sm text-amber-100/85">
        <label className="block">
          Frame interval{" "}
          <input
            className="mt-1 w-full rounded border border-amber-700/30 bg-[#1a120b] p-2 text-amber-50"
            type="number"
            min={1}
            value={frameInterval}
            onChange={(e) => setFrameInterval(+e.target.value)}
          />
        </label>
        <label className="block">
          Max frames (2–1000){" "}
          <input
            className="mt-1 w-full rounded border border-amber-700/30 bg-[#1a120b] p-2 text-amber-50"
            type="number"
            min={2}
            max={1000}
            value={maxFrames}
            onChange={(e) => setMaxFrames(+e.target.value)}
          />
        </label>
        <label className="block">
          Feature type{" "}
          <select
            className="mt-1 w-full rounded border border-amber-700/30 bg-[#1a120b] p-2 text-amber-50"
            value={featureType}
            onChange={(e) => setFeatureType(e.target.value)}
          >
            <option>SIFT</option>
            <option>ORB</option>
          </select>
        </label>
        <label className="block">
          Mesh depth (1–12){" "}
          <input
            className="mt-1 w-full rounded border border-amber-700/30 bg-[#1a120b] p-2 text-amber-50"
            type="number"
            min={1}
            max={12}
            value={meshDepth}
            onChange={(e) => setMeshDepth(+e.target.value)}
          />
        </label>
        <label className="block">
          Voxel size{" "}
          <input
            className="mt-1 w-full rounded border border-amber-700/30 bg-[#1a120b] p-2 text-amber-50"
            type="number"
            step="0.01"
            min={0.001}
            value={voxelSize}
            onChange={(e) => setVoxelSize(+e.target.value)}
          />
        </label>
      </div>
      <div className="mt-4 grid grid-cols-2 gap-2">
        <button
          type="button"
          disabled={busy}
          className="rounded-xl bg-gradient-to-r from-orange-500 to-amber-500 p-3 font-semibold text-white disabled:opacity-50"
          onClick={doExtract}
        >
          {busy ? "Processing…" : "Extract"}
        </button>
        <button
          type="button"
          disabled={busy}
          className="rounded-xl bg-gradient-to-r from-emerald-500 to-green-500 p-3 font-semibold text-white disabled:opacity-50"
          onClick={runReconstructOnly}
        >
          Reconstruct
        </button>
      </div>
      <div className="mt-4 grid grid-cols-2 gap-2">
        {Object.entries(downloadUrls).map(([k, u]) => (
          <a
            key={k}
            href={fullUrl(u)}
            className="rounded-lg border border-amber-700/30 bg-[#1d140d] p-2 text-center text-xs text-amber-100 hover:bg-[#2a1c12]"
          >
            {k}
          </a>
        ))}
        {videoId ? (
          <a
            href={meshZipUrl(videoId)}
            className="col-span-2 rounded-lg bg-gradient-to-r from-orange-600 to-amber-600 p-2 text-center text-xs font-semibold text-white hover:brightness-110"
          >
            Download all.zip (PLY+OBJ+STL)
          </a>
        ) : null}
      </div>
    </section>
  );
}
