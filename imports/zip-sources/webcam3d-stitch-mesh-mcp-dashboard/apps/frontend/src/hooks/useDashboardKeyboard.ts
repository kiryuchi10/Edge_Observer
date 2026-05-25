import { useEffect } from "react";
import { usePipelineStore } from "../store/pipelineStore";

// Keyboard shortcuts:
// 1-5: page switch
// R: reset logs/pipeline
export function useDashboardKeyboard() {
  const { setActivePage, resetPipeline } = usePipelineStore();

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      if (e.key === "1") setActivePage("webcam");
      if (e.key === "2") setActivePage("stitch");
      if (e.key === "3") setActivePage("mesh");
      if (e.key === "4") setActivePage("validation");
      if (e.key === "5") setActivePage("documents");
      if (e.key.toLowerCase() === "r") resetPipeline();
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [setActivePage, resetPipeline]);
}
