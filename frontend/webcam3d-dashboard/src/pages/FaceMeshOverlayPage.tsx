import FaceMeshVideoOverlay from "../components/FaceMeshVideoOverlay";
import MeshViewer3D from "../components/MeshViewer3D";
import { usePipelineStore } from "../store/pipelineStore";

export default function FaceMeshOverlayPage() {
  const { meshUrl } = usePipelineStore();
  return (
    <div className="space-y-4">
      <header className="rounded-2xl border border-slate-800 bg-slate-900 p-4">
        <h2 className="text-xl font-bold text-white">Face Mesh Overlay</h2>
        <p className="text-sm text-slate-400">
          Select nose / eyes / cheeks / mouth regions, then build a 3D mesh or save training samples.
        </p>
      </header>
      <FaceMeshVideoOverlay />
      {meshUrl ? (
        <section>
          <h3 className="mb-2 text-lg font-semibold text-white">Generated face mesh preview</h3>
          <MeshViewer3D />
        </section>
      ) : null}
    </div>
  );
}
