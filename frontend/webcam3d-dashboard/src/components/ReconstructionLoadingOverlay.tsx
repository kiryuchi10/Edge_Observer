import { Check, Loader2 } from "lucide-react";
import type { PipelineStatus } from "../store/pipelineStore";

export type LoadingStep = {
  id: string;
  label: string;
  /** idle | active | done */
  state: "idle" | "active" | "done";
};

function stepsForStatus(status: PipelineStatus, progress: number): LoadingStep[] {
  const done = (id: string, label: string): LoadingStep => ({ id, label, state: "done" });
  const active = (id: string, label: string): LoadingStep => ({ id, label, state: "active" });
  const idle = (id: string, label: string): LoadingStep => ({ id, label, state: "idle" });

  const order = [
    { id: "capture", label: "사진·프레임 처리 완료" },
    { id: "quality", label: "이미지 선명도·위치 확인 중" },
    { id: "stitch2d", label: "2D 스티치 (top / facade / bottom)" },
    { id: "recon3d", label: "3D 재구성 · TSDF 볼륨" },
    { id: "mesh", label: "메시 추출 · 얼굴 마스크 피팅" },
    { id: "done", label: "완료 — 결과 미리보기" },
  ];

  const idx =
    status === "recording" || status === "uploading"
      ? 0
      : status === "extracting"
        ? progress < 28
          ? 0
          : 1
        : status === "reconstructing"
          ? progress < 55
            ? 2
            : progress < 85
              ? 3
              : 4
          : status === "modeling"
            ? 4
            : status === "complete"
              ? 5
              : status === "error"
                ? -1
                : -2;

  if (idx === -2) return [];
  if (idx === -1) {
    return order.map((s, i) => (i < 3 ? done(s.id, s.label) : idle(s.id, s.label)));
  }

  return order.map((s, i) => {
    if (i < idx) return done(s.id, s.label);
    if (i === idx) return active(s.id, s.label);
    return idle(s.id, s.label);
  });
}

type Props = {
  status: PipelineStatus;
  progress: number;
  visible: boolean;
  title?: string;
  subtitle?: string;
};

export default function ReconstructionLoadingOverlay({
  status,
  progress,
  visible,
  title = "잠시만 기다려 주세요…",
  subtitle = "2D 스티치와 3D 재구성이 진행 중입니다. 곧 결과를 보여 드립니다.",
}: Props) {
  if (!visible) return null;

  const steps = stepsForStatus(status, progress);
  const allDone = status === "complete";

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-white/95 p-6 backdrop-blur-sm">
      <div className="w-full max-w-md text-center">
        <h1 className="mb-2 text-2xl font-bold text-slate-900">{allDone ? "완료되었습니다" : title}</h1>
        <p className="mb-10 text-sm text-slate-500">
          {allDone ? "3D 메시와 멀티뷰 플롯을 확인하세요." : subtitle}
        </p>
        <ul className="mx-auto max-w-sm space-y-5 text-left">
          {steps.map((step) => (
            <li key={step.id} className="flex items-start gap-3">
              <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center">
                {step.state === "done" ? (
                  <span className="flex h-6 w-6 items-center justify-center rounded-full bg-slate-900 text-white">
                    <Check size={14} strokeWidth={3} />
                  </span>
                ) : step.state === "active" ? (
                  <Loader2 size={22} className="animate-spin text-slate-700" />
                ) : (
                  <span className="h-6 w-6 rounded-full border-2 border-slate-200" />
                )}
              </span>
              <span
                className={
                  step.state === "active"
                    ? "text-base font-medium text-slate-900"
                    : step.state === "done"
                      ? "text-base text-slate-600"
                      : "text-base text-slate-400"
                }
              >
                {step.label}
              </span>
            </li>
          ))}
        </ul>
        {status !== "complete" && status !== "error" ? (
          <div className="mx-auto mt-8 h-1.5 w-48 overflow-hidden rounded-full bg-slate-200">
            <div
              className="h-full rounded-full bg-slate-900 transition-all duration-300"
              style={{ width: `${Math.min(100, Math.max(5, progress))}%` }}
            />
          </div>
        ) : null}
      </div>
    </div>
  );
}
