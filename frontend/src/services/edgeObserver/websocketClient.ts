type ProgressHandler = (msg: { stage?: string; progress?: number; metrics?: Record<string, unknown> }) => void;

export function connectReconstructionWs(sessionId: string, onMessage: ProgressHandler): WebSocket | null {
  if (!sessionId) return null;
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${protocol}//${window.location.host}/api/ws/pipeline/${sessionId}`);
  ws.onmessage = (ev) => {
    try {
      onMessage(JSON.parse(ev.data));
    } catch {
      /* ignore */
    }
  };
  return ws;
}
