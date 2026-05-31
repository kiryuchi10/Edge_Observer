import { api } from "./apiClient";
import pipelineFixtures from "@fixtures/pipeline_fixtures.json";

export async function startSelectedReconstruction(targetId: string, mode = "demo", minViews = 2) {
  const res = await api.post("/api/reconstruction/start-selected", {
    target_id: targetId,
    mode,
    min_views: minViews,
  });
  return res.data;
}

export async function getReconstructionSession(sessionId: string) {
  const res = await api.get(`/api/reconstruction/${sessionId}`);
  return res.data;
}

export async function startReconstructionWithFallback(targetId: string) {
  try {
    const data = await startSelectedReconstruction(targetId, "demo");
    return { ...data, source: "live" as const };
  } catch {
    return {
      status: "success",
      session_id: pipelineFixtures.session_id,
      target_id: targetId,
      mode: "demo",
      stages: pipelineFixtures.stages,
      atlas: {
        accepted_views: ["frame_001", "frame_002", "frame_003"],
        pruned_views: pipelineFixtures.overlap_graph.pruned_views,
        mean_overlap_score: 0.62,
      },
      overlap_graph: pipelineFixtures.overlap_graph,
      mesh_stats: { vertices: 5421, faces: 10625 },
      source: "fixture" as const,
    };
  }
}
