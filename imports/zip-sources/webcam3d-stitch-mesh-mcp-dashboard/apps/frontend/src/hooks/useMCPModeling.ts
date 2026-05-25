import { useState } from "react";
import { runModelingCommand, uploadMesh } from "../api/modelingClient";
import { toAbsoluteUrl } from "../api/client";
import { usePipelineStore } from "../store/pipelineStore";

export function useMCPModeling() {
  const store = usePipelineStore();
  const [command, setCommand] = useState("make cylinder radius 1 height 3");
  const [history, setHistory] = useState<string[]>([]);

  async function run(commandOverride?: string) {
    const text = (commandOverride || command).trim();
    if (!text) return;
    store.setStatus("modeling");
    store.addLog("info", `MCP command: ${text}`);

    const data = await runModelingCommand(text, store.projectId);
    store.setProjectId(data.project_id);
    setHistory((prev) => [text, ...prev].slice(0, 30));

    store.setMetrics({
      vertex_count: data.metrics?.vertex_count || data.metrics?.vertices,
      triangle_count: data.metrics?.triangle_count || data.metrics?.triangles,
    });
    store.setMeshData({
      objUrl: toAbsoluteUrl(data.files.obj),
      plyUrl: toAbsoluteUrl(data.files.ply),
      stlUrl: toAbsoluteUrl(data.files.stl),
      source: "mcp",
    });
    store.setStatus("complete");
    store.addLog("success", data.message || "Primitive generated.");
    return data;
  }

  async function uploadExistingMesh(file: File) {
    store.setStatus("uploading");
    store.addLog("info", `Uploading mesh: ${file.name}`);
    const data = await uploadMesh(file, store.projectId);
    store.setProjectId(data.project_id);
    store.setMeshData({
      objUrl: toAbsoluteUrl(data.files.obj),
      plyUrl: toAbsoluteUrl(data.files.ply),
      stlUrl: toAbsoluteUrl(data.files.stl),
      source: "upload",
    });
    store.setStatus("complete");
    store.addLog("success", "Mesh uploaded to modeling workspace.");
    return data;
  }

  return { command, setCommand, history, run, uploadExistingMesh };
}
