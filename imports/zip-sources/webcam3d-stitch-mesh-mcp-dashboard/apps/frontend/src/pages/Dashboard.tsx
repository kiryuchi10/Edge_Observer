import LogPanel from "../components/LogPanel";
import MetricsPanel from "../components/MetricsPanel";
import Sidebar from "../components/Sidebar";
import TopBar from "../components/TopBar";
import { useDashboardKeyboard } from "../hooks/useDashboardKeyboard";
import { useWebSocket } from "../hooks/useWebSocket";
import { usePipelineStore } from "../store/pipelineStore";
import DocumentsPage from "./DocumentsPage";
import FaceMeshOverlayPage from "./FaceMeshOverlayPage";
import MeshModelingPage from "./MeshModelingPage";
import StitchDiagnosticsPage from "./StitchDiagnosticsPage";
import ValidationPage from "./ValidationPage";
import WebcamStitchPage from "./WebcamStitchPage";

export default function Dashboard() {
  const { activePage, videoId } = usePipelineStore();
  useDashboardKeyboard();
  useWebSocket(videoId);

  const page =
    activePage === "webcam" ? <WebcamStitchPage /> :
    activePage === "faceMesh" ? <FaceMeshOverlayPage /> :
    activePage === "stitch" ? <StitchDiagnosticsPage /> :
    activePage === "mesh" ? <MeshModelingPage /> :
    activePage === "validation" ? <ValidationPage /> :
    <DocumentsPage />;

  return (
    <div className="flex min-h-screen bg-slate-950 text-white">
      <Sidebar />
      <main className="min-w-0 flex-1 p-4">
        <TopBar />
        <div className="grid grid-cols-1 gap-4 2xl:grid-cols-[1fr_360px]">
          <section className="min-w-0">{page}</section>
          <aside className="space-y-4">
            <MetricsPanel />
            <LogPanel />
          </aside>
        </div>
      </main>
    </div>
  );
}
