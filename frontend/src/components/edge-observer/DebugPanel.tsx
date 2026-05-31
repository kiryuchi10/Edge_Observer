import { ChevronDown, ChevronRight } from "lucide-react";
import { useState, type ReactNode } from "react";

type Props = {
  title?: string;
  children: ReactNode;
  defaultOpen?: boolean;
};

export default function DebugPanel({ title = "Advanced / Debug", children, defaultOpen = false }: Props) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className="mt-4 rounded-xl border border-amber-700/30 bg-[#1a120c]/80">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="flex w-full items-center gap-2 px-4 py-3 text-left text-sm font-medium text-amber-200/90"
      >
        {open ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
        {title}
      </button>
      {open ? <div className="border-t border-amber-800/30 px-4 py-3 text-xs text-amber-100/80">{children}</div> : null}
    </div>
  );
}
