import { useReconPipelineStore } from "../../stores/reconPipelineStore";

type Props = { overlaySrc: string | null; videoRef: React.RefObject<HTMLVideoElement> };

export default function WebcamCapture({ overlaySrc, videoRef }: Props) {
  const detections = useReconPipelineStore((s) => s.detections);
  return (
    <div className="relative rounded-lg overflow-hidden bg-black aspect-video">
      <video ref={videoRef} className="absolute inset-0 w-full h-full object-cover opacity-0" muted playsInline />
      <img
        src={overlaySrc ?? undefined}
        alt="stream"
        className="w-full h-full object-contain"
      />
      <div className="absolute top-2 left-2 text-xs bg-black/60 text-green-300 px-2 py-1 rounded">
        {detections.length} detections
      </div>
    </div>
  );
}
