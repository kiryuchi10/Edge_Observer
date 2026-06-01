import { create } from "zustand";

export type Detection = { cls: string; conf: number; bbox: number[]; selected?: boolean };
export type MeshItem = { id: string; verts: number; faces: number; ts: string };
export type LogLine = { time: string; level: string; message: string };
export type Connection = { name: string; status: string };

export const STAGES = [
  { id: "capturing", label: "Capture", c: "#3b82f6" },
  { id: "detecting", label: "Detect", c: "#06b6d4" },
  { id: "segmenting", label: "Segment", c: "#f59e0b" },
  { id: "reconstructing", label: "Recon", c: "#8b5cf6" },
  { id: "exporting", label: "Export", c: "#f97316" },
  { id: "blender_push", label: "Blender", c: "#ec4899" },
] as const;

type ReconPipelineState = {
  running: boolean;
  stageIdx: number;
  detections: Detection[];
  selectedBbox: number[] | null;
  meshId: string | null;
  meshes: MeshItem[];
  logs: LogLine[];
  connections: Connection[];
  fps: number;
  detMs: number;
  segMs: number;
  reconMs: number;
  voxels: number;
  iou: number;
  keyframes: number;
  fragments: number;
  logPaused: boolean;
  setRunning: (v: boolean) => void;
  setStageIdx: (n: number) => void;
  setDetections: (d: Detection[]) => void;
  selectDetection: (idx: number) => void;
  setMeshId: (id: string | null) => void;
  addMesh: (m: MeshItem) => void;
  setLogs: (l: LogLine[]) => void;
  pushLog: (l: LogLine) => void;
  setConnections: (c: Connection[]) => void;
  setMetrics: (m: Partial<Pick<ReconPipelineState, "fps" | "detMs" | "segMs" | "reconMs" | "voxels" | "iou">>) => void;
  setCounts: (kf: number, frag: number) => void;
  setLogPaused: (v: boolean) => void;
};

export const useReconPipelineStore = create<ReconPipelineState>((set, get) => ({
  running: false,
  stageIdx: 0,
  detections: [],
  selectedBbox: null,
  meshId: null,
  meshes: [],
  logs: [],
  connections: [],
  fps: 0,
  detMs: 0,
  segMs: 0,
  reconMs: 0,
  voxels: 0,
  iou: 0.85,
  keyframes: 0,
  fragments: 0,
  logPaused: false,
  setRunning: (running) => set({ running }),
  setStageIdx: (stageIdx) => set({ stageIdx }),
  setDetections: (detections) => set({ detections }),
  selectDetection: (idx) =>
    set({
      detections: get().detections.map((d, i) => ({ ...d, selected: i === idx })),
      selectedBbox: get().detections[idx]?.bbox ?? null,
    }),
  setMeshId: (meshId) => set({ meshId }),
  addMesh: (m) => set({ meshes: [m, ...get().meshes].slice(0, 8) }),
  setLogs: (logs) => set({ logs }),
  pushLog: (l) => set({ logs: [l, ...get().logs].slice(0, 80) }),
  setConnections: (connections) => set({ connections }),
  setMetrics: (m) => set(m),
  setCounts: (keyframes, fragments) => set({ keyframes, fragments }),
  setLogPaused: (logPaused) => set({ logPaused }),
}));
