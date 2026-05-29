import { uploadVideo, videoPlaybackUrl } from "../api/client";
import { usePipelineStore } from "../store/pipelineStore";

export default function UploadPanel() {
  const { setVideoId, setStatus, addLog, setPreviewVideoUrl } = usePipelineStore();
  async function onFile(file?: File) {
    if (!file) return;
    const localUrl = URL.createObjectURL(file);
    setPreviewVideoUrl(localUrl);
    try {
      setStatus("uploading");
      addLog(`Uploading video: ${file.name}`);
      const r = await uploadVideo(file);
      setVideoId(r.video_id);
      URL.revokeObjectURL(localUrl);
      setPreviewVideoUrl(videoPlaybackUrl(r.video_id));
      setStatus("idle");
      addLog(`Video uploaded: ${r.video_id}`);
    } catch (e: any) {
      addLog(e.message || "Upload failed", "error");
      setStatus("error");
    }
  }
  return (
    <section className="rounded-2xl border border-amber-800/40 bg-[#24170f] p-5">
      <h2 className="mb-2 font-bold text-amber-100">Video Upload</h2>
      <p className="mb-3 text-sm text-amber-200/70">Upload MP4/MOV/AVI/WEBM — play while you reconstruct mesh.</p>
      <input
        type="file"
        accept="video/*"
        className="w-full rounded-xl border border-dashed border-amber-700/40 bg-[#1a120b] p-3 text-sm text-amber-200/70"
        onChange={(e) => onFile(e.target.files?.[0])}
      />
    </section>
  );
}
