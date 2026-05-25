import { Square, Video } from "lucide-react";
import { useRef, useState } from "react";
import { usePipelineActions } from "../hooks/usePipelineActions";
import { usePipelineStore } from "../store/pipelineStore";

export default function WebcamRecorder() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);
  const [recording, setRecording] = useState(false);
  const { upload } = usePipelineActions();
  const { addLog, setStatus } = usePipelineStore();

  async function startCamera() {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 1280 }, height: { ideal: 720 } },
      audio: false,
    });
    if (videoRef.current) videoRef.current.srcObject = stream;
    addLog("success", "Webcam started.");
  }

  function startRecording() {
    const stream = videoRef.current?.srcObject as MediaStream | null;
    if (!stream) {
      addLog("warning", "Start webcam before recording.");
      return;
    }
    chunks.current = [];
    recorderRef.current = new MediaRecorder(stream, { mimeType: "video/webm" });
    recorderRef.current.ondataavailable = (e) => chunks.current.push(e.data);
    recorderRef.current.onstop = async () => {
      const blob = new Blob(chunks.current, { type: "video/webm" });
      const file = new File([blob], `webcam-${Date.now()}.webm`, { type: "video/webm" });
      setRecording(false);
      addLog("info", `Recording captured: ${(file.size / 1024 / 1024).toFixed(2)} MB`);
      await upload(file);
    };
    recorderRef.current.start();
    setRecording(true);
    setStatus("recording");
    addLog("info", "Recording started. Move slowly around the object.");
  }

  function stopRecording() {
    recorderRef.current?.stop();
  }

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
      <h2 className="mb-3 text-lg font-bold text-white">Webcam capture</h2>
      <video ref={videoRef} autoPlay playsInline className="aspect-video w-full rounded-xl bg-black object-cover" />
      <div className="mt-4 grid grid-cols-2 gap-2">
        <button onClick={startCamera} className="rounded-xl bg-slate-800 px-4 py-2 text-sm text-white hover:bg-slate-700">
          <Video size={16} className="mr-1 inline" /> Start
        </button>
        {recording ? (
          <button onClick={stopRecording} className="rounded-xl bg-red-600 px-4 py-2 text-sm font-semibold text-white">
            <Square size={16} className="mr-1 inline" /> Stop
          </button>
        ) : (
          <button onClick={startRecording} className="rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white">
            ● Record
          </button>
        )}
      </div>
    </div>
  );
}
