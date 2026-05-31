import { useEffect, useRef } from "react";
import { usePipelineStore } from "../store/pipelineStore";

export default function VideoPreviewPanel() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const { previewVideoUrl, videoId } = usePipelineStore();

  useEffect(() => {
    const el = videoRef.current;
    if (!el || !previewVideoUrl) return;
    el.src = previewVideoUrl;
    el.load();
  }, [previewVideoUrl]);

  if (!previewVideoUrl) {
    return (
      <section className="rounded-2xl border border-amber-800/40 bg-[#24170f] p-4 text-sm text-amber-200/60">
        Upload or record a video to play it here while reconstructing mesh.
      </section>
    );
  }

  return (
    <section className="rounded-2xl border border-amber-800/40 bg-[#24170f] p-4">
      <div className="mb-2 flex items-center justify-between">
        <h2 className="font-bold text-amber-100">Uploaded video</h2>
        {videoId && <span className="font-mono text-xs text-amber-300/70">{videoId.slice(0, 8)}…</span>}
      </div>
      <video
        ref={videoRef}
        controls
        playsInline
        className="aspect-video w-full rounded-xl border border-amber-700/30 bg-black"
      />
      <p className="mt-2 text-xs text-amber-200/60">Play timeline while mesh segments load on the right.</p>
    </section>
  );
}
