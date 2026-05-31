import axios, { isAxiosError } from "axios";

export function formatApiError(error: unknown): string {
  if (isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (Array.isArray(detail)) {
      return detail
        .map((item: { msg?: string; loc?: string[] }) =>
          item.loc ? `${item.loc.join(".")}: ${item.msg}` : item.msg || String(item),
        )
        .join("; ");
    }
    if (typeof detail === "string") return detail;
    if (detail && typeof detail === "object") return JSON.stringify(detail);
    return error.message;
  }
  return error instanceof Error ? error.message : "Request failed";
}

/** Empty string = Vite dev proxy → unified backend :8000 */
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";
export const api = axios.create({ baseURL: API_BASE_URL, timeout: 120000 });

export async function checkApiHealth(): Promise<{ ok: boolean; message: string }> {
  try {
    const res = await api.get("/api/health", { timeout: 5000 });
    if (res.data?.status === "ok") return { ok: true, message: "API :8000 connected" };
    return { ok: false, message: "API health unexpected response" };
  } catch {
    return {
      ok: false,
      message:
        "Cannot reach unified backend on :8000. Run: .\\scripts\\start_unified_demo.ps1",
    };
  }
}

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
    max_frames: Math.max(2, Math.min(1000, Math.round(params.maxFrames))),
    mesh_depth: Math.max(1, Math.min(12, Math.round(params.meshDepth))),
    voxel_size: Math.max(0.001, Math.min(1, Number(params.voxelSize))),
  });
  return res.data;
}

export async function fetchPipelineViews(videoId: string) {
  const res = await api.get(`/api/process/pipeline-views/${videoId}`);
  return res.data as {
    panels: Record<string, string>;
    labels: string[];
    source_frame?: string;
    frame_count?: number;
  };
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
  region_labels?: Record<string, string>;
  training_sample_id: string | null;
  blender?: { status: string; message?: string; files?: Record<string, string> };
};

export async function buildFaceMeshFromSelection(params: {
  landmarks: Array<{ id: number; x: number; y: number }>;
  polygons: Array<{ id: string; label: string; indices: number[]; category: string }>;
  selectedPolygonIds: string[];
  projectId?: string | null;
  videoId?: string | null;
  saveTrainingSample?: boolean;
  refineInBlender?: boolean;
  exportFormat?: string;
}): Promise<FaceMeshBuildResponse> {
  const res = await api.post("/api/face-mesh/build-from-selection", {
    landmarks: params.landmarks,
    polygons: params.polygons,
    selected_polygon_ids: params.selectedPolygonIds,
    project_id: params.projectId || undefined,
    video_id: params.videoId || undefined,
    save_training_sample: params.saveTrainingSample ?? false,
    refine_in_blender: params.refineInBlender ?? false,
    export_format: params.exportFormat || "glb",
  });
  return res.data;
}

export async function fitFaceLandmarks(params: {
  landmarks: Array<{ id: number; x: number; y: number }>;
  anchors: Record<string, { x: number; y: number }>;
}) {
  const res = await api.post("/api/face-mesh/fit-landmarks", {
    landmarks: params.landmarks,
    anchors: params.anchors,
  });
  return res.data as { landmarks: Array<{ id: number; x: number; y: number }>; transform: number[][] };
}

export async function detectFaceRoi(params: {
  image_b64?: string;
  landmarks?: Array<{ id: number; x: number; y: number }>;
}) {
  const res = await api.post("/api/face-mesh/detect-roi", params);
  return res.data as {
    bbox: { x: number; y: number; w: number; h: number };
    mask_png_b64: string | null;
    method: string;
  };
}

export async function fetchStitchMultiplot(params: { image_b64?: string; title?: string }) {
  const res = await api.post("/api/face-mesh/stitch-views-multiplot", params);
  return res.data as { panels: Record<string, string>; labels: string[] };
}

export async function openBlender(params?: {
  filePath?: string;
  meshUrl?: string;
  projectId?: string;
  objectId?: string;
  videoId?: string;
  filename?: string;
}) {
  const res = await api.post("/api/blender/open", {
    file_path: params?.filePath,
    mesh_url: params?.meshUrl,
    project_id: params?.projectId,
    object_id: params?.objectId,
    video_id: params?.videoId,
    filename: params?.filename || "mesh.obj",
  });
  return res.data as { status: string; message: string; pid?: number; path?: string; blender?: string };
}

export async function openMeshInBlender(params: {
  meshUrl?: string;
  projectId?: string;
  objectId?: string;
  videoId?: string;
  filename?: string;
}) {
  const res = await api.post("/api/face-mesh/open-in-blender", {
    mesh_url: params.meshUrl,
    project_id: params.projectId,
    object_id: params.objectId,
    video_id: params.videoId,
    filename: params.filename || "mesh.obj",
  });
  return res.data as { status: string; message: string; path?: string };
}

export async function buildFaceMeshAndOpenBlender(params: {
  landmarks: Array<{ id: number; x: number; y: number }>;
  polygons: Array<{ id: string; label: string; indices: number[]; category: string }>;
  selectedPolygonIds: string[];
  projectId?: string | null;
  videoId?: string | null;
  refineInBlender?: boolean;
}) {
  const res = await api.post("/api/face-mesh/build-and-open-blender", {
    landmarks: params.landmarks,
    polygons: params.polygons,
    selected_polygon_ids: params.selectedPolygonIds,
    project_id: params.projectId || undefined,
    video_id: params.videoId || undefined,
    save_training_sample: false,
    refine_in_blender: params.refineInBlender ?? true,
    export_format: "glb",
  });
  return res.data;
}

export async function mcpOpenBlender(params: {
  filePath?: string;
  meshUrl?: string;
  projectId?: string;
  objectId?: string;
  videoId?: string;
}) {
  const res = await api.post("/api/v1/mcp", {
    jsonrpc: "2.0",
    method: "blender/open",
    params: {
      file_path: params.filePath,
      mesh_url: params.meshUrl,
      project_id: params.projectId,
      object_id: params.objectId,
      video_id: params.videoId,
    },
    id: 1,
  });
  return res.data?.result ?? res.data;
}

export async function mcpOpenMeshInBlender(params: {
  meshUrl?: string;
  projectId?: string;
  objectId?: string;
  videoId?: string;
}) {
  const res = await api.post("/api/v1/mcp", {
    jsonrpc: "2.0",
    method: "blender/open-mesh",
    params: {
      mesh_url: params.meshUrl,
      project_id: params.projectId,
      object_id: params.objectId,
      video_id: params.videoId,
    },
    id: 1,
  });
  return res.data?.result ?? res.data;
}

export async function refineMeshInBlender(projectId: string, objectId: string, exportFormat = "glb") {
  const res = await api.post("/api/face-mesh/refine-blender", {
    project_id: projectId,
    object_id: objectId,
    export_format: exportFormat,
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

/** Stream uploaded source video for in-dashboard playback (proxied to :8000). */
export function videoPlaybackUrl(videoId: string): string {
  return `${API_BASE_URL}/api/upload/video/${videoId}/stream`;
}

/** @deprecated alias — use fullUrl */
export function getDownloadUrl(relativeUrl: string): string {
  return fullUrl(relativeUrl);
}

/** @deprecated alias — use meshZipUrl */
export function getAllOutputsZipUrl(videoId: string): string {
  return meshZipUrl(videoId);
}
