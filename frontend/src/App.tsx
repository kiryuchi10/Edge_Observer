import { useState } from "react";
import Dashboard from "./pages/Dashboard";
import ReconPipelinePage from "./pages/ReconPipelinePage";

export default function App() {
  const [view, setView] = useState<"legacy" | "recon">("recon");
  return (
    <>
      <nav className="fixed top-2 right-2 z-50 flex gap-2 text-xs">
        <button
          type="button"
          className={`px-3 py-1 rounded ${view === "recon" ? "bg-cyan-600" : "bg-slate-700"}`}
          onClick={() => setView("recon")}
        >
          3D Recon (new)
        </button>
        <button
          type="button"
          className={`px-3 py-1 rounded ${view === "legacy" ? "bg-cyan-600" : "bg-slate-700"}`}
          onClick={() => setView("legacy")}
        >
          Legacy dashboard
        </button>
      </nav>
      {view === "recon" ? <ReconPipelinePage /> : <Dashboard />}
    </>
  );
}
