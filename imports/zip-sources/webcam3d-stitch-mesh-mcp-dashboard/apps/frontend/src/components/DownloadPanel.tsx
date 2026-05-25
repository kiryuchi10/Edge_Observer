import { usePipelineStore } from "../store/pipelineStore";

export default function DownloadPanel() {
  const { meshData } = usePipelineStore();
  const files = [
    ["OBJ", meshData.objUrl],
    ["PLY", meshData.plyUrl],
    ["STL", meshData.stlUrl],
    ["ZIP", meshData.zipUrl],
    ["PointCloud", meshData.pointcloudUrl],
  ].filter(([, url]) => Boolean(url));

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
      <h2 className="mb-3 text-lg font-bold text-white">Downloads</h2>
      {files.length === 0 ? (
        <p className="text-sm text-slate-500">No files yet. Run reconstruction or MCP modeling.</p>
      ) : (
        <div className="grid grid-cols-2 gap-2">
          {files.map(([label, url]) => (
            <a key={label} href={url as string} className="rounded-xl bg-slate-800 px-4 py-2 text-center text-sm font-semibold text-white hover:bg-slate-700">
              {label}
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
