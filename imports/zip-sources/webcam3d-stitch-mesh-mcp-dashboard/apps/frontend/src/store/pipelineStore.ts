import { create } from "zustand";
import type {
  MeshData,
  PipelineLog,
  PipelineMetrics,
  PipelineStatus,
  SidebarItem,
} from "../types/pipeline";

const now = () => new Date().toISOString();

const newLog = (level: PipelineLog["level"], message: string): PipelineLog => ({
  id: crypto.randomUUID?.() || `${Date.now()}-${Math.random()}`,
  timestamp: now(),
  level,
  message,
});

type PipelineStore = {
  activePage: SidebarItem;
  status: PipelineStatus;
  progress: number;
  videoId: string | null;
  projectId: string | null;
  metrics: PipelineMetrics;
  meshData: MeshData;
  logs: PipelineLog[];
  selectedFrameA: number;
  selectedFrameB: number;

  setActivePage: (page: SidebarItem) => void;
  setStatus: (status: PipelineStatus) => void;
  setProgress: (progress: number) => void;
  setVideoId: (id: string | null) => void;
  setProjectId: (id: string | null) => void;
  setMetrics: (metrics: Partial<PipelineMetrics>) => void;
  setMeshData: (data: Partial<MeshData>) => void;
  addLog: (level: PipelineLog["level"], message: string) => void;
  clearLogs: () => void;
  resetPipeline: () => void;
  setSelectedFrames: (a: number, b: number) => void;
};

export const usePipelineStore = create<PipelineStore>((set) => ({
  activePage: "webcam",
  status: "idle",
  progress: 0,
  videoId: null,
  projectId: null,
  metrics: { quality_grade: "-" },
  meshData: {},
  logs: [newLog("info", "Dashboard initialized. Upload or record a video to start.")],
  selectedFrameA: 0,
  selectedFrameB: 1,

  setActivePage: (page) => set({ activePage: page }),
  setStatus: (status) => set({ status }),
  setProgress: (progress) => set({ progress: Math.max(0, Math.min(100, progress)) }),
  setVideoId: (id) => set({ videoId: id }),
  setProjectId: (id) => set({ projectId: id }),
  setMetrics: (metrics) =>
    set((state) => ({ metrics: { ...state.metrics, ...metrics } })),
  setMeshData: (data) =>
    set((state) => ({ meshData: { ...state.meshData, ...data } })),
  addLog: (level, message) =>
    set((state) => ({ logs: [...state.logs, newLog(level, message)].slice(-200) })),
  clearLogs: () => set({ logs: [] }),
  resetPipeline: () =>
    set({
      status: "idle",
      progress: 0,
      videoId: null,
      metrics: { quality_grade: "-" },
      meshData: {},
      logs: [newLog("info", "Pipeline reset.")],
    }),
  setSelectedFrames: (a, b) => set({ selectedFrameA: a, selectedFrameB: b }),
}));
