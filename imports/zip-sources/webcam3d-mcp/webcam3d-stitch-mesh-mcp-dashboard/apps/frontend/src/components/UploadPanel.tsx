import { uploadVideo } from "../api/client";
import { usePipelineStore } from "../store/pipelineStore";

export default function UploadPanel() {
  const { setVideoId, setStatus, addLog } = usePipelineStore();
  async function onFile(file?: File) {
    if (!file) return;
    try { setStatus("uploading"); addLog(`Uploading video: ${file.name}`); const r = await uploadVideo(file); setVideoId(r.video_id); setStatus("idle"); addLog(`Video uploaded: ${r.video_id}`); }
    catch(e:any){ addLog(e.message || "Upload failed", "error"); setStatus("error"); }
  }
  return <section className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
    <h2 className="mb-2 font-bold text-white">Video Upload</h2>
    <p className="mb-3 text-sm text-slate-400">Upload MP4/MOV/AVI/WEBM for frame extraction and meshing.</p>
    <input type="file" accept="video/*" className="w-full rounded-xl border border-dashed border-slate-700 bg-slate-950 p-3 text-sm text-slate-400" onChange={e=>onFile(e.target.files?.[0])}/>
  </section>;
}
