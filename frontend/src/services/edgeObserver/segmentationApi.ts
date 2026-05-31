import { api } from "./apiClient";

export type SegmentationMask = {
  mask_id: string;
  class_name: string;
  confidence: number;
  bbox: number[];
  area: number;
  centroid: number[];
};

export async function runSegmentation(frameId: string, mode = "face") {
  const res = await api.post("/api/segmentation/run", { frame_id: frameId, mode });
  return res.data as { frame_id: string; mode: string; masks: SegmentationMask[] };
}

export async function runSegmentationWithFallback(frameId: string, mode = "face") {
  try {
    const data = await runSegmentation(frameId, mode);
    return { ...data, source: "live" as const };
  } catch {
    return {
      frame_id: frameId,
      mode,
      masks: [
        {
          mask_id: "mask_fixture_001",
          class_name: mode === "face" ? "face" : "object",
          confidence: 0.91,
          bbox: [120, 80, 240, 260],
          area: 32000,
          centroid: [210, 180],
        },
      ],
      source: "fixture" as const,
    };
  }
}
