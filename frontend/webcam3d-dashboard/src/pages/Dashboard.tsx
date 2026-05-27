import { useState } from "react";
import Sidebar, { type SidebarItem } from "../components/Sidebar";
import UploadPanel from "../components/UploadPanel";
import WebcamRecorder from "../components/WebcamRecorder";
import CommandPanel from "../components/CommandPanel";
import ControlPanel from "../components/ControlPanel";
import MetricsPanel from "../components/MetricsPanel";
import LogPanel from "../components/LogPanel";
import MeshViewer3D from "../components/MeshViewer3D";
import FaceMeshOverlayPage from "./FaceMeshOverlayPage";
import BackendStatusBanner from "../components/BackendStatusBanner";
import { usePipelineStore } from "../store/pipelineStore";
import { useWebSocket } from "../hooks/useWebSocket";

const TITLES: Record<SidebarItem, { title: string; subtitle: string }> = {
  webcam: { title: "Webcam / Record", subtitle: "Record video and extract frames for reconstruction." },
  faceMesh: { title: "Face Mesh Overlay", subtitle: "Selectable polygon mesh over live webcam video." },
  stitch: { title: "Stitch", subtitle: "Panorama / pair stitch diagnostics (edge-agent)." },
  mesh: { title: "3D / Mesh", subtitle: "Preview reconstructed or command-generated meshes." },
  modeling: { title: "MCP 3D Commands", subtitle: "Open3D primitives via natural-language commands." },
  validation: { title: "Validation", subtitle: "Quality checks and reconstruction recommendations." },
  docs: { title: "Documents", subtitle: "Workflow notes and command reference." },
};

export default function Dashboard() {
  const [activeItem, setActiveItem] = useState<SidebarItem>("webcam");
  const { status, videoId, projectId } = usePipelineStore();
  useWebSocket(videoId);
  const meta = TITLES[activeItem];

  const main =
    activeItem === "faceMesh" ? (
      <FaceMeshOverlayPage />
    ) : (
      <div className="grid grid-cols-12 gap-5">
        <section className="col-span-12 space-y-5 xl:col-span-3">
          {(activeItem === "webcam" || activeItem === "mesh") && <WebcamRecorder />}
          {(activeItem === "webcam" || activeItem === "stitch") && <UploadPanel />}
          <MetricsPanel />
        </section>
        <section className="col-span-12 space-y-5 xl:col-span-6">
          {(activeItem === "mesh" || activeItem === "modeling" || activeItem === "webcam") && <MeshViewer3D />}
          <LogPanel />
        </section>
        <section className="col-span-12 space-y-5 xl:col-span-3">
          {(activeItem === "modeling" || activeItem === "mesh") && <CommandPanel />}
          {(activeItem === "webcam" || activeItem === "validation") && <ControlPanel />}
        </section>
      </div>
    );

  return (
    <div className="flex min-h-screen bg-slate-950 text-slate-100">
      <Sidebar activeItem={activeItem} setActiveItem={setActiveItem} isRecording={status === "recording"} />
      <main className="flex-1 overflow-y-auto p-6">
        <header className="mb-5 flex items-center justify-between rounded-2xl border border-slate-800 bg-slate-900 p-5">
          <div>
            <h1 className="text-2xl font-bold">{meta.title}</h1>
            <p className="text-sm text-slate-400">{meta.subtitle}</p>
          </div>
          <div className="text-right text-xs text-slate-400">
            <p>Status: <b className="text-blue-300">{status}</b></p>
            <p>Video: {videoId || "none"}</p>
            <p>Project: {projectId || "none"}</p>
          </div>
        </header>
        <BackendStatusBanner />
        {main}
      </main>
    </div>
  );
}
