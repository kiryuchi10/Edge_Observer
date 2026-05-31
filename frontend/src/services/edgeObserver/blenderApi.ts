import { openBlender } from "../../api/client";

export async function openBlenderForMesh(meshId?: string) {
  return openBlender({
    meshUrl: meshId ? `/api/mesh/download/${meshId}?format=obj` : undefined,
  });
}
