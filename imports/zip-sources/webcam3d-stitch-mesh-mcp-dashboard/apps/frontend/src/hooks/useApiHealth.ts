import { useCallback, useEffect, useState } from "react";
import { healthCheck } from "../api/client";
import { usePipelineStore } from "../store/pipelineStore";

export function useApiHealth() {
  const [isOnline, setIsOnline] = useState(false);
  const [features, setFeatures] = useState<string[]>([]);
  const { addLog } = usePipelineStore();

  const refresh = useCallback(async () => {
    try {
      const data = await healthCheck();
      setIsOnline(data.status === "ok");
      setFeatures(data.features || []);
      addLog("success", "Backend health check passed.");
    } catch {
      setIsOnline(false);
      setFeatures([]);
      addLog("error", "Backend is offline. Start FastAPI on port 8000.");
    }
  }, [addLog]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { isOnline, features, refresh };
}
