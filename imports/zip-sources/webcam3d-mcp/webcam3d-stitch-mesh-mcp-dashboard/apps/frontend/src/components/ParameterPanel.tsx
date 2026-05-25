type Props = {
  frameInterval: number;
  setFrameInterval: (v: number) => void;
  maxFrames: number;
  setMaxFrames: (v: number) => void;
  featureType: string;
  setFeatureType: (v: string) => void;
  meshDepth: number;
  setMeshDepth: (v: number) => void;
  voxelSize: number;
  setVoxelSize: (v: number) => void;
};

export default function ParameterPanel(props: Props) {
  return (
    <div className="rounded-2xl border border-slate-700 bg-slate-900 p-4">
      <h2 className="mb-3 text-lg font-semibold text-white">2. Parameters</h2>
      <label className="mb-2 block text-sm text-slate-300">Frame Interval
        <input type="number" value={props.frameInterval} onChange={(e) => props.setFrameInterval(Number(e.target.value))} className="mt-1 w-full rounded bg-slate-800 p-2 text-white" />
      </label>
      <label className="mb-2 block text-sm text-slate-300">Max Frames
        <input type="number" value={props.maxFrames} onChange={(e) => props.setMaxFrames(Number(e.target.value))} className="mt-1 w-full rounded bg-slate-800 p-2 text-white" />
      </label>
      <label className="mb-2 block text-sm text-slate-300">Feature Type
        <select value={props.featureType} onChange={(e) => props.setFeatureType(e.target.value)} className="mt-1 w-full rounded bg-slate-800 p-2 text-white">
          <option value="SIFT">SIFT - accurate</option>
          <option value="ORB">ORB - fast</option>
        </select>
      </label>
      <label className="mb-2 block text-sm text-slate-300">Mesh Depth
        <input type="number" value={props.meshDepth} onChange={(e) => props.setMeshDepth(Number(e.target.value))} className="mt-1 w-full rounded bg-slate-800 p-2 text-white" />
      </label>
      <label className="block text-sm text-slate-300">Voxel Size
        <input type="number" step="0.01" value={props.voxelSize} onChange={(e) => props.setVoxelSize(Number(e.target.value))} className="mt-1 w-full rounded bg-slate-800 p-2 text-white" />
      </label>
    </div>
  );
}

// TODO:
// - Add reconstruction mode: sparse_sfm / colmap / depth / aruco.
// - Add quality presets: fast / balanced / quality.
