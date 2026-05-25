import { useState } from "react";
import {
  extractFrames,
  metricFromReconstruction,
  reconstructMesh,
  toAbsoluteUrl,
  uploadVideo,
} from "../api/client";
import { PIPELINE_DEFAULTS } from "../config/pipelineDefaults";
import { usePipelineStore } from "../store/pipelineStore";

export function usePipelineActions() {
  const store = usePipelineStore();
  const [params, setParams] = useState({ ...PIPELINE_DEFAULTS });

  async function upload(file: File) {
    store.setStatus("uploading");
    store.setProgress(5);
    store.addLog("info", `Uploading video: ${file.name}`);
    const data = await uploadVideo(file, (p) => store.setProgress(Math.min(35, p * 0.35)));
    store.setVideoId(data.video_id);
    store.setStatus("uploaded");
    store.setProgress(35);
    store.addLog("success", `Upload complete. video_id=${data.video_id}`);
    return data;
  }

  async function extract() {
    if (!store.videoId) throw new Error("Upload or record a video first.");
    store.setStatus("extracting");
    store.setProgress(40);
    store.addLog("info", "Extracting frames with OpenCV...");
    const data = await extractFrames({
      video_id: store.videoId,
      frame_interval: params.frameInterval,
      max_frames: params.maxFrames,
      blur_filter_enabled: params.blurFilterEnabled,
      blur_threshold: params.blurThreshold,
      duplicate_filter_enabled: params.duplicateFilterEnabled,
    });
    store.setMetrics({
      frame_count: data.frame_count,
      skipped_blur_count: data.skipped_blur_count,
      skipped_duplicate_count: data.skipped_duplicate_count,
    });
    store.setStatus("extracted");
    store.setProgress(55);
    store.addLog("success", `Extracted ${data.frame_count} frames.`);
    return data;
  }

  async function reconstruct() {
    if (!store.videoId) throw new Error("Upload or record a video first.");
    store.setStatus("reconstructing");
    store.setProgress(65);
    store.addLog("info", "Running sparse SfM reconstruction and Open3D meshing...");
    const data = await reconstructMesh({
      video_id: store.videoId,
      feature_type: params.featureType,
      max_frames: params.maxFrames,
      mesh_depth: params.meshDepth,
      voxel_size: params.voxelSize,
    });
    store.setMetrics(metricFromReconstruction(data));
    store.setMeshData({
      objUrl: toAbsoluteUrl(data.download_urls.mesh_obj),
      plyUrl: toAbsoluteUrl(data.download_urls.mesh_ply),
      stlUrl: toAbsoluteUrl(data.download_urls.mesh_stl),
      zipUrl: toAbsoluteUrl(data.download_urls.zip || `/api/mesh/${data.video_id}/download/all.zip`),
      pointcloudUrl: toAbsoluteUrl(data.download_urls.pointcloud_ply),
      source: "reconstruction",
    });
    store.setStatus("complete");
    store.setProgress(100);
    store.addLog("success", "Mesh reconstruction complete. Preview or download the result.");
    return data;
  }

  return { params, setParams, upload, extract, reconstruct };
}
