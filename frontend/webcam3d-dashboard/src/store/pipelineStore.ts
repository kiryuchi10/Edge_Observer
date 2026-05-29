import { create } from "zustand";

export type PipelineStatus = "idle" | "recording" | "uploading" | "extracting" | "reconstructing" | "modeling" | "complete" | "error";
export type PipelineLog = { timestamp: string; level: "info" | "warning" | "error"; message: string };

interface Store {
  status: PipelineStatus;
  /** True from Extract/Reconstruct click until mesh done (or error dismissed). */
  loadingOverlayOpen: boolean;
  videoId: string | null;
  projectId: string | null;
  lastObjectId: string | null;
  progress: number;
  metrics: Record<string, number>;
  logs: PipelineLog[];
  meshUrl: string | null;
  previewVideoUrl: string | null;
  downloadUrls: Record<string, string>;
  /** polygon id → human label from face mesh build */
  faceMeshRegionLabels: Record<string, string> | null;
  /** base64 panel images from /api/process/pipeline-views */
  pipelineViewPanels: Record<string, string> | null;
  setLoadingOverlayOpen: (open: boolean) => void;
  setPipelineViewPanels: (panels: Record<string, string> | null) => void;
  setFaceMeshRegionLabels: (labels: Record<string, string> | null) => void;
  setStatus: (s: PipelineStatus) => void;
  setVideoId: (id: string | null) => void;
  setProjectId: (id: string | null) => void;
  setLastObjectId: (id: string | null) => void;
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
  loadingOverlayOpen: false,
  videoId: null,
  projectId: null,
  lastObjectId: null,
  progress: 0,
  metrics: {},
  logs: [],
  meshUrl: null,
  previewVideoUrl: null,
  downloadUrls: {},
  faceMeshRegionLabels: null,
  pipelineViewPanels: null,
  setLoadingOverlayOpen: (loadingOverlayOpen) => set({ loadingOverlayOpen }),
  setPipelineViewPanels: (pipelineViewPanels) => set({ pipelineViewPanels }),
  setFaceMeshRegionLabels: (faceMeshRegionLabels) => set({ faceMeshRegionLabels }),
  setStatus: (status) => set({ status }),
  setVideoId: (videoId) => set({ videoId }),
  setProjectId: (projectId) => set({ projectId }),
  setLastObjectId: (lastObjectId) => set({ lastObjectId }),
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
      loadingOverlayOpen: false,
      videoId: null,
      projectId: null,
      lastObjectId: null,
      progress: 0,
      metrics: {},
      logs: [],
      meshUrl: null,
      previewVideoUrl: null,
      downloadUrls: {},
      faceMeshRegionLabels: null,
      pipelineViewPanels: null,
    }),
}));
