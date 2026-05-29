import { create } from "zustand";

export type PipelineStatus = "idle" | "recording" | "uploading" | "extracting" | "reconstructing" | "modeling" | "complete" | "error";
export type PipelineLog = { timestamp: string; level: "info" | "warning" | "error"; message: string };

interface Store {
  status: PipelineStatus;
  videoId: string | null;
  projectId: string | null;
  progress: number;
  metrics: Record<string, number>;
  logs: PipelineLog[];
  meshUrl: string | null;
  previewVideoUrl: string | null;
  downloadUrls: Record<string, string>;
  setStatus: (s: PipelineStatus) => void;
  setVideoId: (id: string | null) => void;
  setProjectId: (id: string | null) => void;
  setProgress: (p: number) => void;
  setMetrics: (m: Record<string, number>) => void;
  addLog: (msg: string, level?: PipelineLog["level"]) => void;
  setMeshUrl: (url: string | null) => void;
  setPreviewVideoUrl: (url: string | null) => void;
  setDownloadUrls: (urls: Record<string, string>) => void;
  reset: () => void;
}

export const usePipelineStore = create<Store>((set) => ({
  status: "idle",
  videoId: null,
  projectId: null,
  progress: 0,
  metrics: {},
  logs: [],
  meshUrl: null,
  previewVideoUrl: null,
  downloadUrls: {},
  setStatus: (status) => set({ status }),
  setVideoId: (videoId) => set({ videoId }),
  setProjectId: (projectId) => set({ projectId }),
  setProgress: (progress) => set({ progress }),
  setMetrics: (metrics) => set((s) => ({ metrics: { ...s.metrics, ...metrics } })),
  addLog: (message, level = "info") => set((s) => ({
    logs: [{ timestamp: new Date().toISOString(), level, message }, ...s.logs].slice(0, 120),
  })),
  setMeshUrl: (meshUrl) => set({ meshUrl }),
  setPreviewVideoUrl: (previewVideoUrl) => set({ previewVideoUrl }),
  setDownloadUrls: (downloadUrls) => set({ downloadUrls }),
  reset: () =>
    set({
      status: "idle",
      videoId: null,
      projectId: null,
      progress: 0,
      metrics: {},
      logs: [],
      meshUrl: null,
      previewVideoUrl: null,
      downloadUrls: {},
    }),
}));
