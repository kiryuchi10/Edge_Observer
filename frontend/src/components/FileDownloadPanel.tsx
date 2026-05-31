import { getAllOutputsZipUrl, getDownloadUrl, ReconstructResponse } from "../api/client";

type Props = { result: ReconstructResponse | null };

export default function FileDownloadPanel({ result }: Props) {
  if (!result) {
    return <div className="rounded-2xl border border-slate-700 bg-slate-900 p-4 text-slate-400">Mesh files will appear here after reconstruction.</div>;
  }

  const files = result.download_urls;
  return (
    <div className="rounded-2xl border border-slate-700 bg-slate-900 p-4">
      <h2 className="mb-3 text-lg font-semibold text-white">4. Download Mesh Files</h2>
      <div className="flex flex-col gap-2">
        <a className="rounded-xl bg-slate-700 px-4 py-2 text-center text-white" href={getDownloadUrl(files.pointcloud_ply)}>Download PointCloud PLY</a>
        <a className="rounded-xl bg-slate-700 px-4 py-2 text-center text-white" href={getDownloadUrl(files.mesh_obj)}>Download Mesh OBJ</a>
        <a className="rounded-xl bg-slate-700 px-4 py-2 text-center text-white" href={getDownloadUrl(files.mesh_ply)}>Download Mesh PLY</a>
        <a className="rounded-xl bg-slate-700 px-4 py-2 text-center text-white" href={getDownloadUrl(files.mesh_stl)}>Download Mesh STL</a>
      </div>
    </div>
  );
}

// TODO:
// - Add ZIP download.
// - Add Blender import guide modal.
// - Add Three.js mesh preview.
