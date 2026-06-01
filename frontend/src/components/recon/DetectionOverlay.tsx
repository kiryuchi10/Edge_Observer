import { useReconPipelineStore } from "../../stores/reconPipelineStore";

export default function DetectionOverlay() {
  const detections = useReconPipelineStore((s) => s.detections);
  const selected = useReconPipelineStore((s) => s.selectedBbox);
  return (
    <ul className="text-sm space-y-1 max-h-40 overflow-auto">
      {detections.map((d, i) => (
        <li key={i} className="font-mono text-slate-300">
          {d.cls} {(d.conf * 100).toFixed(0)}% [{d.bbox.join(",")}]
        </li>
      ))}
      {selected && (
        <li className="text-amber-400 font-semibold">Selected: [{selected.join(",")}]</li>
      )}
    </ul>
  );
}
