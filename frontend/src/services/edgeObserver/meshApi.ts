import meshInventoryJson from "@fixtures/mesh_inventory.json";
import pipelineFixtures from "@fixtures/pipeline_fixtures.json";
import { api } from "./apiClient";
import type { MeshArtifact, MeshInventoryEntry } from "../../types/edgeObserver";

export function getFixtureInventory(): MeshInventoryEntry[] {
  return meshInventoryJson as MeshInventoryEntry[];
}

export async function listMeshArtifacts(): Promise<{ artifacts: MeshArtifact[]; source: string }> {
  try {
    const res = await api.get("/api/mesh/artifacts");
    return { artifacts: res.data.artifacts, source: "live" };
  } catch {
    const inv = getFixtureInventory();
    return {
      artifacts: inv.map((e, i) => ({
        mesh_id: `mesh_${String(i).padStart(3, "0")}`,
        format: e.file.split(".").pop() || "obj",
        vertices: e.vertices,
        faces: e.faces,
        quality_score: Number(pipelineFixtures.mesh_qa.quality_score) || 76,
        download_url: null,
        source: "fixture",
      })),
      source: "fixture",
    };
  }
}

export async function getMeshQa(meshId: string) {
  try {
    const res = await api.get(`/api/mesh/qa/${meshId}`);
    return { ...res.data, source: "live" as const };
  } catch {
    const obj = getFixtureInventory().find((x) => x.file === "mesh.obj")!;
    const qa = pipelineFixtures.mesh_qa;
    return {
      mesh_id: meshId,
      vertices: obj.vertices,
      faces: obj.faces,
      bounds: obj.bounds,
      quality_score: qa.quality_score,
      watertight: qa.watertight,
      connected_components: qa.connected_components,
      non_manifold_edges: qa.non_manifold_edges,
      dot_count: 11240,
      bumpiness_score: 12.5,
      source: "fixture" as const,
    };
  }
}

export async function filterMesh(meshId: string, minSupport = 2) {
  const res = await api.post(`/api/mesh/filter/${meshId}`, { min_support: minSupport });
  return res.data;
}

export function meshDownloadUrl(meshId: string, format = "obj") {
  return `/api/mesh/download/${meshId}?format=${format}`;
}
