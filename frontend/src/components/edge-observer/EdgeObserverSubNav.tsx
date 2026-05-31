import type { EdgeObserverSubPage } from "../../types/edgeObserver";

const NAV: { id: EdgeObserverSubPage; label: string }[] = [
  { id: "overview", label: "Overview" },
  { id: "live-select", label: "Live Select" },
  { id: "recon-lab", label: "Reconstruction Lab" },
  { id: "atlas", label: "Surface Atlas" },
  { id: "mesh-qa", label: "Mesh QA" },
  { id: "blender", label: "Blender Export" },
  { id: "debug", label: "Pipeline Debug" },
  { id: "sessions", label: "Sessions" },
  { id: "artifacts", label: "Artifacts" },
  { id: "prompts", label: "Prompt Center" },
];

type Props = {
  active: EdgeObserverSubPage;
  onChange: (p: EdgeObserverSubPage) => void;
  filter?: string;
};

export default function EdgeObserverSubNav({ active, onChange, filter = "" }: Props) {
  const q = filter.toLowerCase();
  const items = NAV.filter((n) => !q || n.label.toLowerCase().includes(q));
  return (
    <nav className="flex flex-wrap gap-2">
      {items.map(({ id, label }) => (
        <button
          key={id}
          type="button"
          onClick={() => onChange(id)}
          className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
            active === id
              ? "bg-orange-500 text-white shadow shadow-orange-900/40"
              : "border border-amber-700/40 text-amber-200/80 hover:bg-[#2a1d13]"
          }`}
        >
          {label}
        </button>
      ))}
    </nav>
  );
}

export { NAV };
