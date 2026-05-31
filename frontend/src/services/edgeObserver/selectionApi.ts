import { api } from "./apiClient";
import pipelineFixtures from "@fixtures/pipeline_fixtures.json";

export async function createSelection(frameId: string, maskId: string, label: string) {
  const res = await api.post("/api/selection/create", {
    frame_id: frameId,
    mask_id: maskId,
    label,
  });
  return res.data;
}

export async function getCurrentSelection() {
  const res = await api.get("/api/selection/current");
  return res.data;
}

export async function createSelectionWithFallback(frameId: string, maskId: string, label: string) {
  try {
    const data = await createSelection(frameId, maskId, label);
    return { ...data, source: "live" as const };
  } catch {
    const t = pipelineFixtures.target;
    return {
      status: "success",
      target_id: t.target_id,
      label: t.label,
      status_track: t.status,
      observations: t.observations,
      accepted_views: t.accepted_views,
      quality_score: t.quality_score,
      source: "fixture" as const,
    };
  }
}
