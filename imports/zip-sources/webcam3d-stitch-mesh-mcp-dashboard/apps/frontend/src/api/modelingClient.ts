import { api } from "./client";
import type { ModelingCommandResponse, PrimitiveRequest } from "../types/modeling";

export async function runModelingCommand(command: string, projectId?: string | null) {
  const res = await api.post<ModelingCommandResponse>("/api/modeling/command", {
    command,
    project_id: projectId || undefined,
  });
  return res.data;
}

export async function createPrimitive(payload: PrimitiveRequest) {
  const res = await api.post<ModelingCommandResponse>("/api/modeling/primitive", payload);
  return res.data;
}

export async function uploadMesh(file: File, projectId?: string | null) {
  const formData = new FormData();
  formData.append("file", file);
  if (projectId) formData.append("project_id", projectId);
  const res = await api.post<ModelingCommandResponse>("/api/modeling/upload-mesh", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}
