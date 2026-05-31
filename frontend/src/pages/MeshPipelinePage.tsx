import { useState } from "react";
import UploadPanel from "../components/UploadPanel";
import ParameterPanel from "../components/ParameterPanel";
import PipelineStatus from "../components/PipelineStatus";
import FileDownloadPanel from "../components/FileDownloadPanel";
import WebcamRecorder from "../components/WebcamRecorder";
import MeshViewer from "../components/MeshViewer";
import LogPanel from "../components/LogPanel";
import { UploadResponse, ReconstructResponse, extractFrames, reconstructMesh } from "../api/client";

export default function MeshPipelinePage() {
  const [uploadData, setUploadData] = useState<UploadResponse | null>(null);
  const [result, setResult] = useState<ReconstructResponse | null>(null);
  const [status, setStatus] = useState("idle");
  const [logs, setLogs] = useState<string[]>([]);

  function addLog(message: string) {
    setLogs((prev) => [...prev, message]);
  }

  const [frameInterval, setFrameInterval] = useState(10);
  const [maxFrames, setMaxFrames] = useState(40);
  const [featureType, setFeatureType] = useState("SIFT");
  const [meshDepth, setMeshDepth] = useState(8);
  const [voxelSize, setVoxelSize] = useState(0.02);

  async function handleExtractFrames() {
    if (!uploadData) return alert("Upload video first.");
    try {
      setStatus("extracting frames");
      await extractFrames(uploadData.video_id, frameInterval, maxFrames);
      setStatus("frames extracted");
      addLog("Frame extraction completed.");
    } catch (err) {
      console.error(err);
      setStatus("error");
      alert("Frame extraction failed.");
    }
  }

  async function handleReconstruct() {
    if (!uploadData) return alert("Upload video first.");
    try {
      setStatus("reconstructing mesh");
      const data = await reconstructMesh({ videoId: uploadData.video_id, featureType, maxFrames, meshDepth, voxelSize });
      setResult(data);
      setStatus("complete");
      addLog(`Reconstruction completed: ${data.point_count} points, ${data.triangle_count} triangles.`);
    } catch (err) {
      console.error(err);
      setStatus("error");
      alert("Reconstruction failed.");
    }
  }

  return (
    <div className="min-h-screen bg-slate-950 p-6 text-white">
      <header className="mb-6">
        <h1 className="text-3xl font-bold">Webcam 3D Stitch & Mesh Reconstruction</h1>
        <p className="mt-2 text-slate-400">Video/Webcam → Frames → Feature Matching → Pose Estimation → Point Cloud → Mesh</p>
      </header>

      <main className="grid gap-4 lg:grid-cols-3">
        <section className="space-y-4">
          <UploadPanel />
          <ParameterPanel frameInterval={frameInterval} setFrameInterval={setFrameInterval} maxFrames={maxFrames} setMaxFrames={setMaxFrames} featureType={featureType} setFeatureType={setFeatureType} meshDepth={meshDepth} setMeshDepth={setMeshDepth} voxelSize={voxelSize} setVoxelSize={setVoxelSize} />
        </section>

        <section className="space-y-4 rounded-2xl border border-slate-700 bg-slate-900 p-4">
          <h2 className="text-lg font-semibold">Run Pipeline</h2>
          {uploadData && <p className="text-sm text-slate-400">Current video ID: {uploadData.video_id}</p>}
          <button onClick={handleExtractFrames} className="w-full rounded-xl bg-blue-600 px-4 py-3 text-white">Extract Frames</button>
          <button onClick={handleReconstruct} className="w-full rounded-xl bg-green-600 px-4 py-3 text-white">Reconstruct Mesh</button>
          <div className="rounded-xl bg-slate-800 p-4 text-sm text-slate-300">
            <p className="font-semibold text-white">Mechanism:</p>
            <p>Backend extracts frames, detects feature points, estimates camera motion with RANSAC + Essential Matrix, triangulates 3D points, builds a point cloud, then exports OBJ/PLY/STL using Open3D.</p>
          </div>
        </section>

        <section className="space-y-4">
          <PipelineStatus status={status} metrics={result ? { frame_count: result.frame_count, match_count: result.match_count, point_count: result.point_count, vertex_count: result.vertex_count, triangle_count: result.triangle_count } : undefined} />
          <FileDownloadPanel result={result} />

          <MeshViewer hasResult={Boolean(result)} />

          <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
            <h2 className="mb-3 font-bold text-white">Pipeline Logs</h2>
            <div className="max-h-56 overflow-y-auto font-mono text-xs text-slate-300">
              {logs.length === 0 ? <p className="text-slate-500">No logs yet.</p> : logs.map((l, i) => <div key={i}>{l}</div>)}
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}

// TODO:
// - Add WebcamRecorder component.
// - Add MeshViewer component using Three.js.
// - Add project history and logs.
