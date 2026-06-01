import { useEffect, useRef } from "react";
import { useReconPipelineStore } from "../stores/reconPipelineStore";

const WS = `ws://${location.hostname}:8000/ws/mesh`;

export function useMeshSocket() {
  const wsRef = useRef<WebSocket | null>(null);
  const { setMeshId, addMesh, pushLog, setMetrics, setStageIdx } = useReconPipelineStore();

  useEffect(() => {
    const ws = new WebSocket(WS);
    wsRef.current = ws;
    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.mesh_id) {
        setMeshId(msg.mesh_id);
        addMesh({
          id: msg.mesh_id,
          verts: msg.vertices ?? 0,
          faces: msg.faces ?? 0,
          ts: new Date().toLocaleTimeString(),
        });
        pushLog({ time: new Date().toLocaleTimeString(), level: "INFO", message: `GLB exported recon_${msg.mesh_id}` });
        setStageIdx(4);
      }
      if (msg.reconstructor_mode) {
        setMetrics({ reconMs: 32 });
      }
    };
    return () => ws.close();
  }, [setMeshId, addMesh, pushLog, setMetrics, setStageIdx]);

  const reconstruct = () => {
    setStageIdx(3);
    wsRef.current?.send("reconstruct");
    pushLog({ time: new Date().toLocaleTimeString(), level: "INFO", message: "Fragment reconstruction started" });
  };

  const pushBlender = async (meshId: string) => {
    setStageIdx(5);
    const r = await fetch(`/api/blender/push/${meshId}`, { method: "POST" });
    const data = await r.json();
    pushLog({
      time: new Date().toLocaleTimeString(),
      level: data.success ? "INFO" : "WARN",
      message: data.message ?? (data.success ? "BlenderMCP push OK" : "Blender push failed"),
    });
    return data;
  };

  return { reconstruct, pushBlender };
}
