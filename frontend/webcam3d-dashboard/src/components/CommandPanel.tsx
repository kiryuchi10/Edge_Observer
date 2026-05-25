import { useState } from "react";
import { createPrimitive, fullUrl, runModelingCommand, uploadModel } from "../api/client";
import { usePipelineStore } from "../store/pipelineStore";

export default function CommandPanel() {
  const [command, setCommand] = useState("make circle radius 2 height 0.05");
  const { projectId, setProjectId, setStatus, addLog, setMeshUrl, setMetrics, setDownloadUrls } = usePipelineStore();
  async function run(cmd = command) {
    try {
      setStatus("modeling"); addLog(`MCP command: ${cmd}`);
      const r = await runModelingCommand(cmd, projectId);
      setProjectId(r.project_id); setMetrics({ vertex_count: r.metrics.vertex_count, triangle_count: r.metrics.triangle_count, object_count: 1 });
      setDownloadUrls(r.files); setMeshUrl(fullUrl(r.files.obj || r.files.stl)); addLog(`Created ${r.primitive}: ${r.object_id}`); setStatus("complete");
    } catch (e: any) {
      const detail = e?.response?.data?.detail;
      const msg = typeof detail === "string" ? detail : Array.isArray(detail) ? detail.map((x: any) => x?.msg || String(x)).join("; ") : e?.message;
      addLog(msg || "Command failed", "error");
      setStatus("error");
    }
  }
  async function quick(p: string) {
    const cmd =
      p === "circle" ? "make circle radius 1.5 height 0.05"
      : p === "cylinder" ? "make cylinder radius 1 height 3"
      : p === "sphere" ? "make sphere radius 1.5"
      : `make ${p} size 1.5`;
    await run(cmd);
  }
  async function onUpload(file?: File) {
    if (!file) return;
    try { setStatus("uploading"); const r = await uploadModel(file, projectId); setProjectId(r.project_id); setMeshUrl(fullUrl(r.url)); addLog(`Uploaded model: ${r.filename}`); setStatus("complete"); }
    catch(e:any){ addLog(e.message || "Model upload failed", "error"); setStatus("error"); }
  }
  return <section className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
    <h2 className="mb-2 text-lg font-bold text-white">MCP 3D Command Console</h2>
    <p className="mb-4 text-sm text-slate-400">Type commands like <b>make circle radius 2</b>, <b>make cube size 1</b>, <b>make cylinder radius 1 height 3</b>.</p>
    <textarea value={command} onChange={e=>setCommand(e.target.value)} className="mb-3 h-24 w-full rounded-xl border border-slate-700 bg-slate-950 p-3 font-mono text-sm text-slate-100" />
    <button onClick={()=>run()} className="mb-3 w-full rounded-xl bg-blue-600 px-4 py-3 font-semibold text-white hover:bg-blue-500">Run Command → Generate Mesh</button>
    <div className="grid grid-cols-2 gap-2">
      {['circle','cube','cylinder','sphere'].map(p => <button key={p} onClick={()=>quick(p)} className="rounded-lg bg-slate-800 px-3 py-2 text-slate-200 hover:bg-slate-700">Make {p}</button>)}
    </div>
    <div className="mt-4 rounded-xl border border-dashed border-slate-700 p-3">
      <label className="block text-sm text-slate-300">Upload OBJ / PLY / STL</label>
      <input type="file" accept=".obj,.ply,.stl" className="mt-2 text-sm text-slate-400" onChange={e=>onUpload(e.target.files?.[0])}/>
    </div>
  </section>;
}
