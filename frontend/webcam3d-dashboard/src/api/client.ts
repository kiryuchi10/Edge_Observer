import axios from "axios";

/** Empty string = Vite dev proxy → webcam3d-backend :8010 */
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";
export const api = axios.create({ baseURL: API_BASE_URL, timeout: 120000 });

export type UploadResponse = { video_id: string; filename: string; saved_path: string };
export type ReconstructResponse = {
  video_id: string;
  frame_count: number;
  match_count: number;
  point_count: number;
  vertex_count: number;
  triangle_count: number;
  download_urls: Record<string, string>;
};
export type ModelingResponse = {
  project_id: string;
  object_id: string;
  primitive: string;
  command: string;
  files: Record<string, string>;
  metrics: { vertex_count: number; triangle_count: number };
  notes: string[];
};

export async function uploadVideo(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  const res = await api.post("/api/upload/video", formData, { headers: { "Content-Type": "multipart/form-data" } });
  return res.data;
}

export async function extractFrames(videoId: string, frameInterval: number, maxFrames: number) {
  const res = await api.post("/api/process/extract-frames", {
    video_id: videoId,
    frame_interval: frameInterval,
    max_frames: maxFrames,
  });
  return res.data;
}

export async function reconstructMesh(params: { videoId: string; featureType: string; maxFrames: number; meshDepth: number; voxelSize: number; }): Promise<ReconstructResponse> {
  const res = await api.post("/api/process/reconstruct", {
    video_id: params.videoId,
    feature_type: params.featureType,
    max_frames: params.maxFrames,
    mesh_depth: params.meshDepth,
    voxel_size: params.voxelSize,
  });
  return res.data;
}

export async function runModelingCommand(command: string, projectId?: string | null): Promise<ModelingResponse> {
  const res = await api.post("/api/modeling/command", { command, project_id: projectId || undefined });
  return res.data;
}

export async function createPrimitive(primitive: string, projectId?: string | null): Promise<ModelingResponse> {
  const res = await api.post("/api/modeling/primitive", { primitive, project_id: projectId || undefined });
  return res.data;
}

export async function uploadModel(file: File, projectId?: string | null) {
  const fd = new FormData();
  fd.append("file", file);
  if (projectId) fd.append("project_id", projectId);
  const res = await api.post("/api/modeling/upload-mesh", fd, { headers: { "Content-Type": "multipart/form-data" } });
  return res.data;
}

export type FaceMeshBuildResponse = ModelingResponse & {
  built_regions: string[];
  training_sample_id: string | null;
};

export async function buildFaceMeshFromSelection(params: {
  landmarks: Array<{ id: number; x: number; y: number }>;
  polygons: Array<{ id: string; label: string; indices: number[]; category: string }>;
  selectedPolygonIds: string[];
  projectId?: string | null;
  videoId?: string | null;
  saveTrainingSample?: boolean;
}): Promise<FaceMeshBuildResponse> {
  const res = await api.post("/api/face-mesh/build-from-selection", {
    landmarks: params.landmarks,
    polygons: params.polygons,
    selected_polygon_ids: params.selectedPolygonIds,
    project_id: params.projectId || undefined,
    video_id: params.videoId || undefined,
    save_training_sample: params.saveTrainingSample ?? false,
  });
  return res.data;
}

export function fullUrl(relativeUrl?: string): string {
  if (!relativeUrl) return "";
  return relativeUrl.startsWith("http") ? relativeUrl : `${API_BASE_URL}${relativeUrl}`;
}

/** All mesh outputs (PLY/OBJ/STL) as one ZIP — extended.zip API */
export function meshZipUrl(videoId: string): string {
  return `${API_BASE_URL}/api/mesh/${videoId}/download/all.zip`;
}
