import { useEffect, useState } from "react";
import Sidebar, { type SidebarItem } from "../components/Sidebar";
import UploadPanel from "../components/UploadPanel";
import WebcamRecorder from "../components/WebcamRecorder";
import CommandPanel from "../components/CommandPanel";
import ControlPanel from "../components/ControlPanel";
import MetricsPanel from "../components/MetricsPanel";
import LogPanel from "../components/LogPanel";
import MeshViewer3D from "../components/MeshViewer3D";
import VideoPreviewPanel from "../components/VideoPreviewPanel";
import MultiCameraStitchPanel from "../components/MultiCameraStitchPanel";
import EdgeObserverWorkbench from "./EdgeObserverWorkbench";
import FaceMeshOverlayPage from "./FaceMeshOverlayPage";
import BackendStatusBanner from "../components/BackendStatusBanner";
import ReconstructionLoadingOverlay from "../components/ReconstructionLoadingOverlay";
import PipelineMultiViewBoard from "../components/PipelineMultiViewBoard";
import PipelineOrderCard from "../components/PipelineOrderCard";
import { usePipelineStore } from "../store/pipelineStore";
import { useWebSocket } from "../hooks/useWebSocket";

const TITLES: Record<SidebarItem, { title: string; subtitle: string }> = {
  webcam: { title: "Webcam / Record", subtitle: "Record video and extract frames for reconstruction." },
  faceMesh: { title: "Face Mesh Overlay", subtitle: "Selectable polygon mesh over live webcam video." },
  edgeObserver: { title: "Edge Observer 3D", subtitle: "Selected object reconstruction — fixture + live API on :8000." },
  stitch: { title: "Multi-camera stitch", subtitle: "Real config homography → 2D panorama → 3D mesh (Blender GLB/OBJ)." },
  mesh: { title: "3D / Mesh", subtitle: "Preview reconstructed or command-generated meshes." },
  modeling: { title: "MCP 3D Commands", subtitle: "Open3D primitives via natural-language commands." },
  validation: { title: "Validation", subtitle: "Quality checks and reconstruction recommendations." },
  docs: { title: "Documents", subtitle: "Workflow notes and command reference." },
};

export default function Dashboard() {
  const [activeItem, setActiveItem] = useState<SidebarItem>("webcam");
  const { status, videoId, projectId, progress, loadingOverlayOpen, setLoadingOverlayOpen, pipelineViewPanels } =
    usePipelineStore();
  useWebSocket(videoId);

  useEffect(() => {
    if (status === "complete") {
      const t = window.setTimeout(() => setLoadingOverlayOpen(false), 2800);
      return () => window.clearTimeout(t);
    }
    if (status === "error") {
      const t = window.setTimeout(() => setLoadingOverlayOpen(false), 2200);
      return () => window.clearTimeout(t);
    }
  }, [status, setLoadingOverlayOpen]);
  const meta = TITLES[activeItem];

  const main =
    activeItem === "faceMesh" ? (
      <FaceMeshOverlayPage />
    ) : activeItem === "edgeObserver" ? (
      <EdgeObserverWorkbench />
    ) : (
      <div className="grid grid-cols-12 gap-5">
        <section className="col-span-12 space-y-5 xl:col-span-3">
          {(activeItem === "webcam" || activeItem === "mesh") && <WebcamRecorder />}
          {(activeItem === "webcam" || activeItem === "stitch") && <UploadPanel />}
          {(activeItem === "webcam" || activeItem === "mesh" || activeItem === "stitch") && <VideoPreviewPanel />}
          <MetricsPanel />
          {(activeItem === "webcam" || activeItem === "mesh") && <PipelineOrderCard />}
        </section>
        <section className="col-span-12 space-y-5 xl:col-span-6">
          {activeItem === "stitch" && <MultiCameraStitchPanel />}
          {(activeItem === "mesh" || activeItem === "modeling" || activeItem === "webcam" || activeItem === "stitch") && (
            <MeshViewer3D />
          )}
          {pipelineViewPanels && (activeItem === "webcam" || activeItem === "mesh") ? (
            <PipelineMultiViewBoard panels={pipelineViewPanels} />
          ) : null}
          <LogPanel />
        </section>
        <section className="col-span-12 space-y-5 xl:col-span-3">
          {(activeItem === "modeling" || activeItem === "mesh") && <CommandPanel />}
          {(activeItem === "webcam" || activeItem === "validation") && <ControlPanel />}
        </section>
      </div>
    );

  return (
    <div className="flex min-h-screen bg-gradient-to-br from-[#1b130c] via-[#2a1a0e] to-[#120d08] text-amber-50">
      <ReconstructionLoadingOverlay
        status={status}
        progress={progress}
        visible={loadingOverlayOpen}
        subtitle={
          status === "extracting"
            ? "프레임을 추출하고 있습니다…"
            : status === "reconstructing"
              ? "3D 메시를 생성하고 있습니다. 완료될 때까지 잠시만 기다려 주세요."
              : "2D 스티치와 3D 재구성이 진행 중입니다."
        }
      />
      <Sidebar activeItem={activeItem} setActiveItem={setActiveItem} isRecording={status === "recording"} />
      <main className="flex-1 overflow-y-auto p-6">
        <header className="mb-5 flex items-center justify-between rounded-2xl border border-amber-700/40 bg-gradient-to-r from-[#2f1f13] to-[#3b2818] p-5 shadow-[0_10px_30px_rgba(245,158,11,0.15)]">
          <div>
            <h1 className="text-2xl font-bold text-amber-100">{meta.title}</h1>
            <p className="text-sm text-amber-200/70">{meta.subtitle}</p>
          </div>
          <div className="text-right text-xs text-amber-200/75">
            <p>Status: <b className="text-orange-300">{status}</b></p>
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
