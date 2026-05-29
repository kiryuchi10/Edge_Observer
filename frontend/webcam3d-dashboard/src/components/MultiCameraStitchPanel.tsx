import { useEffect, useState } from "react";
import { api, fullUrl } from "../api/client";
import { usePipelineStore } from "../store/pipelineStore";

type ConfigResponse = {
  config_dir: string;
  pipeline_settings: Record<string, unknown>;
  files: Record<string, string>;
};

export default function MultiCameraStitchPanel() {
  const { setMeshUrl, addLog, setStatus } = usePipelineStore();
  const [config, setConfig] = useState<ConfigResponse | null>(null);
  const [files, setFiles] = useState<FileList | null>(null);
  const [cameraNames, setCameraNames] = useState("lamp01,lamp02,lamp03,lamp04,lamp05");
  const [autoHomography, setAutoHomography] = useState(true);
  const [featureType, setFeatureType] = useState("sift");
  const [gridStep, setGridStep] = useState(4);
  const [depthScale, setDepthScale] = useState(0.008);
  const [voxelSize, setVoxelSize] = useState(0.02);
  const [exportFormat, setExportFormat] = useState("glb");
  const [panoramaPreview, setPanoramaPreview] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [lastResult, setLastResult] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    api.get("/api/multi-camera/config").then((r) => setConfig(r.data)).catch(() => {});
  }, []);

  async function runPipeline() {
    if (!files || files.length < 2) {
      alert("Select at least 2 camera images (names should match config: lamp01, lamp02, …)");
      return;
    }
    const fd = new FormData();
    Array.from(files).forEach((f) => fd.append("files", f));
    fd.append("camera_names", cameraNames);
    fd.append(
      "settings_json",
      JSON.stringify({
        auto_homography: autoHomography,
        feature_type: featureType,
        grid_step: gridStep,
        depth_scale: depthScale,
        voxel_size: voxelSize,
        blender_export: true,
        export_format: exportFormat,
      })
    );

    try {
      setBusy(true);
      setStatus("reconstructing");
      addLog("Multi-camera stitch (real config) → panorama → 3D mesh…");
      const res = await api.post("/api/multi-camera/run", fd, {
        headers: { "Content-Type": "multipart/form-data" },
        timeout: 300000,
      });
      setLastResult(res.data);
      const downloads = res.data.downloads as Record<string, string>;
      const meshPath = downloads.mesh_refined || downloads.mesh_obj;
      if (meshPath) setMeshUrl(fullUrl(meshPath));
      const b64 = res.data.outputs?.panorama_jpeg_base64 as string | undefined;
      if (b64) setPanoramaPreview(`data:image/jpeg;base64,${b64}`);
      addLog(`Stitch OK: ${res.data.mesh_stats?.vertices} verts → ${exportFormat.toUpperCase()}`);
      setStatus("complete");
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "Multi-camera stitch failed";
      addLog(msg, "error");
      setStatus("error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="rounded-2xl border border-amber-800/40 bg-[#24170f] p-5 space-y-4">
      <div>
        <h2 className="text-lg font-bold text-amber-100">Multi-camera stitch → 3D</h2>
        <p className="text-xs text-amber-200/65 mt-1">
          Uses real <code className="text-orange-300">config/homo_params.json</code> +{" "}
          <code className="text-orange-300">stitch_params.json</code> (not mock point clouds). Exports OBJ/GLB for Blender.
        </p>
      </div>

      {config && (
        <p className="text-[10px] text-amber-200/50 font-mono truncate" title={config.config_dir}>
          Config: {config.config_dir}
        </p>
      )}

      <label className="block text-sm text-amber-100/85">
        Camera images (2+)
        <input
          type="file"
          multiple
          accept="image/*"
          className="mt-1 w-full rounded border border-amber-700/30 bg-[#1a120b] p-2 text-xs"
          onChange={(e) => setFiles(e.target.files)}
        />
      </label>

      <label className="block text-sm text-amber-100/85">
        Camera IDs (comma-separated, match config members)
        <input
          className="mt-1 w-full rounded border border-amber-700/30 bg-[#1a120b] p-2 text-xs font-mono"
          value={cameraNames}
          onChange={(e) => setCameraNames(e.target.value)}
        />
      </label>

      <div className="grid grid-cols-2 gap-2 text-xs">
        <label className="text-amber-100/80">
          Feature
          <select
            className="mt-1 w-full rounded bg-[#1a120b] border border-amber-700/30 p-2"
            value={featureType}
            onChange={(e) => setFeatureType(e.target.value)}
          >
            <option value="sift">SIFT</option>
            <option value="orb">ORB</option>
          </select>
        </label>
        <label className="text-amber-100/80">
          Export
          <select
            className="mt-1 w-full rounded bg-[#1a120b] border border-amber-700/30 p-2"
            value={exportFormat}
            onChange={(e) => setExportFormat(e.target.value)}
          >
            <option value="glb">GLB (Blender)</option>
            <option value="obj">OBJ</option>
            <option value="fbx">FBX</option>
            <option value="stl">STL</option>
          </select>
        </label>
        <label className="text-amber-100/80">
          Grid step
          <input
            type="number"
            className="mt-1 w-full rounded bg-[#1a120b] border border-amber-700/30 p-2"
            value={gridStep}
            onChange={(e) => setGridStep(+e.target.value)}
          />
        </label>
        <label className="text-amber-100/80">
          Depth scale
          <input
            type="number"
            step="0.001"
            className="mt-1 w-full rounded bg-[#1a120b] border border-amber-700/30 p-2"
            value={depthScale}
            onChange={(e) => setDepthScale(+e.target.value)}
          />
        </label>
        <label className="text-amber-100/80 col-span-2">
          Voxel size
          <input
            type="number"
            step="0.001"
            className="mt-1 w-full rounded bg-[#1a120b] border border-amber-700/30 p-2"
            value={voxelSize}
            onChange={(e) => setVoxelSize(+e.target.value)}
          />
        </label>
      </div>

      <label className="flex items-center gap-2 text-xs text-amber-200/80">
        <input type="checkbox" checked={autoHomography} onChange={(e) => setAutoHomography(e.target.checked)} />
        Auto-estimate homography if config missing (real features, not mock)
      </label>

      <button
        type="button"
        disabled={busy}
        onClick={runPipeline}
        className="w-full rounded-xl bg-gradient-to-r from-orange-500 to-amber-500 py-3 font-semibold text-white disabled:opacity-50"
      >
        {busy ? "Stitching & building 3D…" : "Run stitch → mesh → Blender export"}
      </button>

      {panoramaPreview && (
        <div>
          <p className="text-xs text-amber-200/60 mb-1">2D stitched panorama</p>
          <img src={panoramaPreview} alt="Stitched panorama" className="w-full rounded-lg border border-amber-800/40" />
        </div>
      )}

      {lastResult && (
        <pre className="max-h-32 overflow-auto rounded bg-[#1a120b] p-2 text-[10px] text-amber-200/70">
          {JSON.stringify(lastResult.mesh_stats, null, 2)}
        </pre>
      )}
    </section>
  );
}
