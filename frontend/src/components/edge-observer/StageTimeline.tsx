import type { PipelineStage } from "../../types/edgeObserver";

type Props = { stages: PipelineStage[] };

export default function StageTimeline({ stages }: Props) {
  return (
    <ol className="space-y-2">
      {stages.map((s) => (
        <li key={s.stage} className="rounded-lg border border-amber-800/30 bg-[#1f150e] px-3 py-2">
          <div className="flex items-center justify-between text-sm">
            <span className="font-medium text-amber-100">{s.stage}</span>
            <span className="text-orange-300">{s.progress}%</span>
          </div>
          <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-[#120d08]">
            <div
              className="h-full rounded-full bg-gradient-to-r from-orange-500 to-amber-400"
              style={{ width: `${Math.min(100, s.progress)}%` }}
            />
          </div>
        </li>
      ))}
    </ol>
  );
}
