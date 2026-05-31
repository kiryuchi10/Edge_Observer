import { usePipelineStore } from "../store/pipelineStore";

const STEPS = [
  { key: "upload", label: "1. 녹화 / 업로드", statuses: ["recording", "uploading", "idle"] },
  { key: "extract", label: "2. 프레임 추출", statuses: ["extracting"] },
  { key: "sfm", label: "3. SfM · 포인트 클라우드", statuses: ["reconstructing"] },
  { key: "mesh", label: "4. 메시 생성 (Poisson)", statuses: ["reconstructing"] },
  { key: "views", label: "5. 멀티뷰 플롯", statuses: ["complete"] },
  { key: "preview", label: "6. 3D 미리보기", statuses: ["complete"] },
] as const;

export default function PipelineOrderCard() {
  const { status, progress } = usePipelineStore();

  function stepState(idx: number): "done" | "active" | "pending" {
    const order = ["upload", "extract", "sfm", "mesh", "views", "preview"];
    const current =
      status === "uploading" || status === "recording"
        ? 0
        : status === "extracting"
          ? 1
          : status === "reconstructing"
            ? progress < 70
              ? 2
              : 3
            : status === "complete"
              ? 5
              : status === "error"
                ? -1
                : 0;
    if (current < 0) return idx <= 1 ? "done" : "pending";
    if (idx < current) return "done";
    if (idx === current) return "active";
    return "pending";
  }

  return (
    <section className="rounded-2xl border border-amber-800/30 bg-[#1a120b]/80 p-4">
      <h3 className="mb-2 text-sm font-bold text-amber-100">파이프라인 순서</h3>
      <ol className="space-y-1.5 text-xs">
        {STEPS.map((s, i) => {
          const st = stepState(i);
          return (
            <li
              key={s.key}
              className={
                st === "active"
                  ? "font-semibold text-orange-300"
                  : st === "done"
                    ? "text-emerald-400"
                    : "text-amber-200/50"
              }
            >
              {st === "done" ? "✓ " : st === "active" ? "● " : "○ "}
              {s.label}
            </li>
          );
        })}
      </ol>
      <p className="mt-2 text-[10px] text-amber-200/45">
        Extract = 2→3→4→5 자동 실행. 진행률 100%는 메시·멀티뷰까지 완료 후입니다.
      </p>
    </section>
  );
}
