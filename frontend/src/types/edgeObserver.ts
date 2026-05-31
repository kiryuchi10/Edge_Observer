export type EdgeObserverSubPage =
  | "overview"
  | "live-select"
  | "recon-lab"
  | "atlas"
  | "mesh-qa"
  | "blender"
  | "debug"
  | "sessions"
  | "artifacts"
  | "prompts";

export type FrameRecord = {
  frame_id: string;
  timestamp_ms: number;
  blur_score: number;
  feature_count: number;
  pose_confidence: number;
  mask_iou_prev: number;
  overlap_score: number;
  usable: boolean;
  decision: string;
  reject_reason?: string;
};

export type PipelineStage = {
  stage: string;
  progress: number;
  [key: string]: unknown;
};

export type MeshInventoryEntry = {
  file: string;
  size_bytes: number;
  vertices: number;
  faces: number;
  bounds: number[][] | null;
};

export type TargetTrack = {
  target_id: string;
  label: string;
  status: string;
  observations: number;
  accepted_views: number;
  quality_score: number;
};

export type MeshArtifact = {
  mesh_id: string;
  format: string;
  vertices: number;
  faces: number;
  quality_score: number;
  download_url: string | null;
  source: string;
};

export type ApiSource = "live" | "fixture";
