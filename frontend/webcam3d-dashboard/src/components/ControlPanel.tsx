import { useState } from "react";
import { extractFrames, fullUrl, meshZipUrl, reconstructMesh } from "../api/client";
import { usePipelineStore } from "../store/pipelineStore";

export default function ControlPanel() {
  const { videoId, addLog, setStatus, setProgress, setMetrics, setMeshUrl, setDownloadUrls, downloadUrls } = usePipelineStore();
  const [frameInterval, setFrameInterval] = useState(10);
  const [maxFrames, setMaxFrames] = useState(40);
  const [featureType, setFeatureType] = useState("SIFT");
  const [meshDepth, setMeshDepth] = useState(8);
  const [voxelSize, setVoxelSize] = useState(0.02);
  async function doExtract(){ if(!videoId) return alert("Upload/record video first"); try{ setStatus("extracting"); setProgress(20); addLog("Extracting frames..."); const r=await extractFrames(videoId, frameInterval, maxFrames); setMetrics({frame_count:r.frame_count}); setProgress(45); addLog(`Extracted ${r.frame_count} frames`);}catch(e:any){addLog(e.message,"error"); setStatus("error");}}
  async function doRecon(){ if(!videoId) return alert("Upload/record video first"); try{ setStatus("reconstructing"); setProgress(60); addLog("Running SfM + Open3D mesh reconstruction..."); const r=await reconstructMesh({videoId, featureType, maxFrames, meshDepth, voxelSize}); setMetrics({frame_count:r.frame_count,match_count:r.match_count,point_count:r.point_count,vertex_count:r.vertex_count,triangle_count:r.triangle_count}); setDownloadUrls(r.download_urls); setMeshUrl(fullUrl(r.download_urls.mesh_obj)); setProgress(100); setStatus("complete"); addLog("Mesh reconstruction complete");}catch(e:any){addLog(e.message,"error"); setStatus("error");}}
  return <section className="rounded-2xl border border-amber-800/40 bg-[#24170f] p-5 shadow-[0_8px_20px_rgba(245,158,11,0.12)]">
    <h2 className="mb-4 text-lg font-bold text-amber-100">Reconstruction Controls</h2>
    <div className="space-y-3 text-sm text-amber-100/85">
      <label className="block">Frame interval <input className="mt-1 w-full rounded border border-amber-700/30 bg-[#1a120b] p-2 text-amber-50" type="number" value={frameInterval} onChange={e=>setFrameInterval(+e.target.value)}/></label>
      <label className="block">Max frames <input className="mt-1 w-full rounded border border-amber-700/30 bg-[#1a120b] p-2 text-amber-50" type="number" value={maxFrames} onChange={e=>setMaxFrames(+e.target.value)}/></label>
      <label className="block">Feature type <select className="mt-1 w-full rounded border border-amber-700/30 bg-[#1a120b] p-2 text-amber-50" value={featureType} onChange={e=>setFeatureType(e.target.value)}><option>SIFT</option><option>ORB</option></select></label>
      <label className="block">Mesh depth <input className="mt-1 w-full rounded border border-amber-700/30 bg-[#1a120b] p-2 text-amber-50" type="number" value={meshDepth} onChange={e=>setMeshDepth(+e.target.value)}/></label>
      <label className="block">Voxel size <input className="mt-1 w-full rounded border border-amber-700/30 bg-[#1a120b] p-2 text-amber-50" type="number" step="0.01" value={voxelSize} onChange={e=>setVoxelSize(+e.target.value)}/></label>
    </div>
    <div className="mt-4 grid grid-cols-2 gap-2"><button className="rounded-xl bg-gradient-to-r from-orange-500 to-amber-500 p-3 font-semibold text-white" onClick={doExtract}>Extract</button><button className="rounded-xl bg-gradient-to-r from-emerald-500 to-green-500 p-3 font-semibold text-white" onClick={doRecon}>Reconstruct</button></div>
    <div className="mt-4 grid grid-cols-2 gap-2">
      {Object.entries(downloadUrls).map(([k,u]) => <a key={k} href={fullUrl(u)} className="rounded-lg border border-amber-700/30 bg-[#1d140d] p-2 text-center text-xs text-amber-100 hover:bg-[#2a1c12]">{k}</a>)}
      {videoId && <a href={meshZipUrl(videoId)} className="col-span-2 rounded-lg bg-gradient-to-r from-orange-600 to-amber-600 p-2 text-center text-xs font-semibold text-white hover:brightness-110">Download all.zip (PLY+OBJ+STL)</a>}
    </div>
  </section>;
}
