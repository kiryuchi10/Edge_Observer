import { NAV_ITEMS } from "../config/navigation";
import { usePipelineStore } from "../store/pipelineStore";

export default function Sidebar() {
  const { activePage, setActivePage, status, videoId, projectId } = usePipelineStore();

  return (
    <aside className="flex h-screen w-72 shrink-0 flex-col border-r border-slate-800 bg-slate-950 p-4">
      <div className="mb-6 rounded-2xl bg-slate-900 p-4">
        <div className="text-xl font-bold text-white">Webcam3D</div>
        <div className="text-xs text-slate-400">Reconstruction + MCP Studio</div>
      </div>

      <nav className="flex-1 space-y-2">
        {NAV_ITEMS.map(({ id, label, description, icon: Icon }) => {
          const active = activePage === id;
          return (
            <button
              key={id}
              onClick={() => setActivePage(id)}
              className={`w-full rounded-xl p-3 text-left transition ${
                active ? "bg-blue-600 text-white" : "text-slate-300 hover:bg-slate-900"
              }`}
            >
              <div className="flex items-center gap-3">
                <Icon size={18} />
                <span className="font-medium">{label}</span>
              </div>
              <p className={`mt-1 pl-8 text-xs ${active ? "text-blue-100" : "text-slate-500"}`}>
                {description}
              </p>
            </button>
          );
        })}
      </nav>

      <div className="space-y-2 rounded-2xl border border-slate-800 bg-slate-900 p-4 text-xs text-slate-400">
        <div className="flex justify-between"><span>Status</span><span className="text-slate-200">{status}</span></div>
        <div className="truncate">Video: <span className="text-slate-300">{videoId || "none"}</span></div>
        <div className="truncate">Project: <span className="text-slate-300">{projectId || "none"}</span></div>
      </div>
    </aside>
  );
}
