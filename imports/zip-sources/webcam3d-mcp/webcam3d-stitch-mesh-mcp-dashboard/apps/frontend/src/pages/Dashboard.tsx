import { useState } from "react";
import Sidebar from "../components/Sidebar";
import UploadPanel from "../components/UploadPanel";
import WebcamRecorder from "../components/WebcamRecorder";
import CommandPanel from "../components/CommandPanel";
import ControlPanel from "../components/ControlPanel";
import MetricsPanel from "../components/MetricsPanel";
import LogPanel from "../components/LogPanel";
import MeshViewer3D from "../components/MeshViewer3D";
import { usePipelineStore } from "../store/pipelineStore";
import { useWebSocket } from "../hooks/useWebSocket";

type Item = "webcam" | "stitch" | "mesh" | "modeling" | "validation" | "docs";

export default function Dashboard() {
  const [activeItem, setActiveItem] = useState<Item>("webcam");
  const { status, videoId, projectId } = usePipelineStore();
  useWebSocket(videoId);
  return <div className="flex min-h-screen bg-slate-950 text-slate-100">
    <Sidebar activeItem={activeItem} setActiveItem={setActiveItem} isRecording={status === "recording"}/>
    <main className="flex-1 overflow-y-auto p-6">
      <header className="mb-5 flex items-center justify-between rounded-2xl border border-slate-800 bg-slate-900 p-5">
        <div><h1 className="text-2xl font-bold">Webcam / Stitch / 3D Modeling Dashboard</h1><p className="text-sm text-slate-400">Video meshing + command-based MCP primitive generation</p></div>
        <div className="text-right text-xs text-slate-400"><p>Status: <b className="text-blue-300">{status}</b></p><p>Video: {videoId || "none"}</p><p>Project: {projectId || "none"}</p></div>
      </header>
      <div className="grid grid-cols-12 gap-5">
        <section className="col-span-12 space-y-5 xl:col-span-3">
          <WebcamRecorder />
          <UploadPanel />
          <MetricsPanel />
        </section>
        <section className="col-span-12 space-y-5 xl:col-span-6">
          <MeshViewer3D />
          <LogPanel />
        </section>
        <section className="col-span-12 space-y-5 xl:col-span-3">
          <CommandPanel />
          <ControlPanel />
        </section>
      </div>
    </main>
  </div>;
}
