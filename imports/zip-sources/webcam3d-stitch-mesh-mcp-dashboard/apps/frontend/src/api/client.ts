import axios from "axios";
import { API_BASE_URL } from "../config/appConfig";
import type { PipelineMetrics } from "../types/pipeline";

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000,
});

export const toAbsoluteUrl = (url?: string) => {
  if (!url) return undefined;
  if (url.startsWith("http")) return url;
  return `${API_BASE_URL}${url}`;
};

export type UploadResponse = {
  video_id: string;
  filename: string;
  saved_path: string;
  file_size_mb?: number;
};

export type ExtractFramesResponse = {
  video_id: string;
  frame_count: number;
  frames?: string[];
  preview_frames?: string[];
  preview_frame_urls?: string[];
  skipped_blur_count?: number;
  skipped_duplicate_count?: number;
  frame_quality_summary?: Record<string, unknown>;
};

export type ReconstructResponse = {
  video_id: string;
  frame_count?: number;
  match_count?: number;
  point_count?: number;
  vertex_count?: number;
  triangle_count?: number;
  download_urls: {
    pointcloud_ply?: string;
    mesh_obj?: string;
    mesh_ply?: string;
    mesh_stl?: string;
    zip?: string;
  };
};

export async function healthCheck() {
  const res = await api.get("/api/health");
  return res.data;
}

export async function uploadVideo(file: File, onProgress?: (percent: number) => void) {
  const formData = new FormData();
  formData.append("file", file);

  const res = await api.post<UploadResponse>("/api/upload/video", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (event) => {
      if (!event.total || !onProgress) return;
      onProgress(Math.round((event.loaded * 100) / event.total));
    },
  });
  return res.data;
}

export async function extractFrames(payload: {
  video_id: string;
  frame_interval: number;
  max_frames: number;
  blur_filter_enabled?: boolean;
  blur_threshold?: number;
  duplicate_filter_enabled?: boolean;
}) {
  const res = await api.post<ExtractFramesResponse>("/api/process/extract-frames", payload);
  return res.data;
}

export async function reconstructMesh(payload: {
  video_id: string;
  feature_type: string;
  max_frames: number;
  mesh_depth: number;
  voxel_size: number;
}) {
  const res = await api.post<ReconstructResponse>("/api/process/reconstruct", payload);
  return res.data;
}

export function metricFromReconstruction(data: ReconstructResponse): PipelineMetrics {
  return {
    frame_count: data.frame_count,
    raw_matches: data.match_count,
    good_matches: data.match_count,
    point_count: data.point_count,
    vertex_count: data.vertex_count,
    triangle_count: data.triangle_count,
  };
}
