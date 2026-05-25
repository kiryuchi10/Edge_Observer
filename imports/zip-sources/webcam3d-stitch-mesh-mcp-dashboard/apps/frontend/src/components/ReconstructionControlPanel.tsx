import { usePipelineActions } from "../hooks/usePipelineActions";
import { usePipelineStore } from "../store/pipelineStore";

export default function ReconstructionControlPanel() {
  const { params, setParams, extract, reconstruct } = usePipelineActions();
  const { videoId, status, addLog } = usePipelineStore();

  async function safeRun(fn: () => Promise<unknown>) {
    try {
      await fn();
    } catch (e) {
      addLog("error", e instanceof Error ? e.message : "Pipeline failed.");
    }
  }

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
      <h2 className="mb-4 text-lg font-bold text-white">Reconstruction controls</h2>

      <label className="mb-3 block text-sm text-slate-300">
        Frame interval: {params.frameInterval}
        <input type="range" min={1} max={30} value={params.frameInterval}
          onChange={(e) => setParams((p) => ({ ...p, frameInterval: Number(e.target.value) }))}
          className="w-full" />
      </label>

      <label className="mb-3 block text-sm text-slate-300">
        Max frames: {params.maxFrames}
        <input type="range" min={10} max={200} step={5} value={params.maxFrames}
          onChange={(e) => setParams((p) => ({ ...p, maxFrames: Number(e.target.value) }))}
          className="w-full" />
      </label>

      <label className="mb-3 block text-sm text-slate-300">
        Feature type
        <select value={params.featureType}
          onChange={(e) => setParams((p) => ({ ...p, featureType: e.target.value }))}
          className="mt-1 w-full rounded-xl bg-slate-800 p-2 text-white">
          <option value="SIFT">SIFT - robust</option>
          <option value="ORB">ORB - fast</option>
        </select>
      </label>

      <label className="mb-3 block text-sm text-slate-300">
        Mesh depth: {params.meshDepth}
        <input type="range" min={5} max={12} value={params.meshDepth}
          onChange={(e) => setParams((p) => ({ ...p, meshDepth: Number(e.target.value) }))}
          className="w-full" />
      </label>

      <div className="mt-4 grid grid-cols-2 gap-2">
        <button disabled={!videoId || status === "extracting"} onClick={() => safeRun(extract)}
          className="rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white disabled:bg-slate-700 disabled:text-slate-500">
          Extract frames
        </button>
        <button disabled={!videoId || status === "reconstructing"} onClick={() => safeRun(reconstruct)}
          className="rounded-xl bg-green-600 px-4 py-2 text-sm font-semibold text-white disabled:bg-slate-700 disabled:text-slate-500">
          Reconstruct mesh
        </button>
      </div>
    </div>
  );
}
