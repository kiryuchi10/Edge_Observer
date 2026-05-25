type Props = {
  status: string;
  metrics?: {
    frame_count?: number;
    match_count?: number;
    point_count?: number;
    vertex_count?: number;
    triangle_count?: number;
  };
};

export default function PipelineStatus({ status, metrics }: Props) {
  return (
    <div className="rounded-2xl border border-slate-700 bg-slate-900 p-4">
      <h2 className="mb-3 text-lg font-semibold text-white">3. Pipeline Status</h2>
      <p className="mb-3 text-slate-300">Current status: <span className="font-semibold text-green-400">{status}</span></p>
      {metrics && (
        <div className="space-y-1 text-sm text-slate-300">
          <p>Frames: {metrics.frame_count ?? "-"}</p>
          <p>Matches: {metrics.match_count ?? "-"}</p>
          <p>Point Cloud Points: {metrics.point_count ?? "-"}</p>
          <p>Mesh Vertices: {metrics.vertex_count ?? "-"}</p>
          <p>Mesh Triangles: {metrics.triangle_count ?? "-"}</p>
        </div>
      )}
    </div>
  );
}

// TODO:
// - Add progress bar.
// - Add processing logs panel.
// - Connect WebSocket updates.
