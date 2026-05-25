import StatusBadge from "./StatusBadge";
import { usePipelineStore } from "../store/pipelineStore";

type Props = {
  title: string;
  subtitle: string;
};

export default function PageHeader({ title, subtitle }: Props) {
  const { status } = usePipelineStore();
  return (
    <div className="mb-4 flex items-start justify-between gap-4">
      <div>
        <h1 className="text-2xl font-bold text-white">{title}</h1>
        <p className="mt-1 text-sm text-slate-400">{subtitle}</p>
      </div>
      <StatusBadge status={status} />
    </div>
  );
}
