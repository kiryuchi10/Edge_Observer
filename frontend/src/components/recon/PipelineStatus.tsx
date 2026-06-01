import { useReconPipelineStore } from "../../stores/reconPipelineStore";

export default function PipelineStatus() {
  const stageIdx = useReconPipelineStore((s) => s.stageIdx);
  const frames = useReconPipelineStore((s) => s.keyframes);
  const meshId = useReconPipelineStore((s) => s.meshId);
  const phase = frames > 0 ? "phase2" : "phase1";
  return (
    <div className="text-sm space-y-1 text-slate-300">
      <div>Phase: <span className="text-cyan-400">{phase}</span> · stage {stageIdx}</div>
      <div>Fragment keyframes: {frames} / 9</div>
      <div>Last mesh: {meshId ?? "—"}</div>
    </div>
  );
}
