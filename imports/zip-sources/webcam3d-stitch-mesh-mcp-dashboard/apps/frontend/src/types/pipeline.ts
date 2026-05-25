export type SidebarItem = "webcam" | "faceMesh" | "stitch" | "mesh" | "validation" | "documents";

export type PipelineStatus =
  | "idle"
  | "checking"
  | "recording"
  | "uploading"
  | "uploaded"
  | "extracting"
  | "extracted"
  | "matching"
  | "reconstructing"
  | "meshing"
  | "modeling"
  | "validating"
  | "complete"
  | "error";

export type LogLevel = "info" | "warning" | "error" | "success";

export type PipelineLog = {
  id: string;
  timestamp: string;
  level: LogLevel;
  message: string;
};

export type PipelineMetrics = {
  frame_count?: number;
  skipped_blur_count?: number;
  skipped_duplicate_count?: number;
  keypoints?: number;
  raw_matches?: number;
  good_matches?: number;
  inliers?: number;
  inlier_ratio?: number;
  point_count?: number;
  vertex_count?: number;
  triangle_count?: number;
  processing_time_ms?: number;
  quality_grade?: "A" | "B" | "C" | "D" | "-";
};

export type MeshData = {
  objUrl?: string;
  plyUrl?: string;
  stlUrl?: string;
  zipUrl?: string;
  pointcloudUrl?: string;
  source?: "reconstruction" | "mcp" | "upload";
};

export type DashboardMode = {
  id: SidebarItem;
  title: string;
  subtitle: string;
};
