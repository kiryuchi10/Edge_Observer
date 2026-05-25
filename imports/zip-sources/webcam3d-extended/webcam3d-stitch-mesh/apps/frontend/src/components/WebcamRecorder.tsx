import { useRef, useState } from "react";
import { uploadVideo, UploadResponse } from "../api/client";

type Props = {
  onUploaded: (data: UploadResponse) => void;
};

export default function WebcamRecorder({ onUploaded }: Props) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  const [isCameraOn, setIsCameraOn] = useState(false);
  const [isRecording, setIsRecording] = useState(false);

  async function startCamera() {
    // 목적: 브라우저 웹캠 stream을 가져와 사용자가 물체를 여러 방향에서 촬영하게 함.
    // TODO: 해상도 선택, FPS 선택, 후면/전면 카메라 선택 UI 추가.
    const stream = await navigator.mediaDevices.getUserMedia({
      video: true,
      audio: false,
    });

    if (videoRef.current) {
      videoRef.current.srcObject = stream;
    }

    setIsCameraOn(true);
  }

  function startRecording() {
    const stream = videoRef.current?.srcObject as MediaStream | null;
    if (!stream) return;

    chunksRef.current = [];

    // MediaRecorder는 browser-native video recording API.
    // 결과 webm을 FastAPI upload endpoint에 그대로 전송.
    const recorder = new MediaRecorder(stream, { mimeType: "video/webm" });
    recorderRef.current = recorder;

    recorder.ondataavailable = (event) => {
      if (event.data.size > 0) chunksRef.current.push(event.data);
    };

    recorder.onstop = async () => {
      const blob = new Blob(chunksRef.current, { type: "video/webm" });
      const file = new File([blob], "webcam_recording.webm", { type: "video/webm" });

      // 녹화 종료 후 즉시 backend로 업로드.
      // TODO: 업로드 전 preview confirm step 추가.
      const result = await uploadVideo(file);
      onUploaded(result);
    };

    recorder.start();
    setIsRecording(true);
  }

  function stopRecording() {
    recorderRef.current?.stop();
    setIsRecording(false);
  }

  return (
    <div className="rounded-2xl border border-slate-700 bg-slate-900 p-4">
      <h2 className="mb-3 text-lg font-semibold text-white">Webcam Recorder</h2>

      <video
        ref={videoRef}
        autoPlay
        playsInline
        muted
        className="mb-3 aspect-video w-full rounded-xl bg-black object-cover"
      />

      <div className="flex gap-2">
        <button
          onClick={startCamera}
          className="rounded-xl bg-slate-700 px-4 py-2 text-white"
        >
          {isCameraOn ? "Camera On" : "Start Camera"}
        </button>

        {!isRecording ? (
          <button
            onClick={startRecording}
            disabled={!isCameraOn}
            className="rounded-xl bg-red-600 px-4 py-2 text-white disabled:bg-slate-600"
          >
            Record
          </button>
        ) : (
          <button
            onClick={stopRecording}
            className="rounded-xl bg-yellow-600 px-4 py-2 text-white"
          >
            Stop & Upload
          </button>
        )}
      </div>

      <p className="mt-3 text-xs text-slate-400">
        Tip: 물체를 중심에 두고 천천히 180~360도 회전 촬영하세요. Feature matching을 위해 표면 텍스처와 조명이 중요합니다.
      </p>
    </div>
  );
}
