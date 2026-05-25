import axios from "axios";

// API base URL. Use apps/frontend/.env to override.
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const api = axios.create({ baseURL: API_BASE_URL });

export type UploadResponse = {
  video_id: string;
  filename: string;
  saved_path: string;
};

export type ExtractResponse = {
  video_id: string;
  frame_count: number;
  frames: string[];
  preview_frames: string[];
};

export type ReconstructResponse = {
  video_id: string;
  frame_count: number;
  match_count: number;
  point_count: number;
  vertex_count: number;
  triangle_count: number;
  download_urls: {
    pointcloud_ply: string;
    mesh_obj: string;
    mesh_ply: string;
    mesh_stl: string;
  };
};

export async function uploadVideo(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  const res = await api.post("/api/upload/video", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}

export async function extractFrames(videoId: string, frameInterval: number, maxFrames: number): Promise<ExtractResponse> {
  const res = await api.post("/api/process/extract-frames", {
    video_id: videoId,
    frame_interval: frameInterval,
    max_frames: maxFrames,
  });
  return res.data;
}

export async function reconstructMesh(params: {
  videoId: string;
  featureType: string;
  maxFrames: number;
  meshDepth: number;
  voxelSize: number;
}): Promise<ReconstructResponse> {
  const res = await api.post("/api/process/reconstruct", {
    video_id: params.videoId,
    feature_type: params.featureType,
    max_frames: params.maxFrames,
    mesh_depth: params.meshDepth,
    voxel_size: params.voxelSize,
  });
  return res.data;
}

export function getDownloadUrl(relativeUrl: string): string {
  return `${API_BASE_URL}${relativeUrl}`;
}

export function getAllOutputsZipUrl(videoId: string): string {
  // 백엔드 ZIP endpoint와 연결.
  // 목적: pointcloud + OBJ + PLY + STL을 한 번에 다운로드.
  return `${API_BASE_URL}/api/mesh/${videoId}/download/all.zip`;
}

// TODO:
// - Add upload progress.
// - Add Axios interceptors for global error handling.
// - Add WebSocket client for reconstruction progress.
