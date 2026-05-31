import { create } from "zustand";
import pipelineFixtures from "@fixtures/pipeline_fixtures.json";
import type { EdgeObserverSubPage, FrameRecord, MeshArtifact, PipelineStage } from "../types/edgeObserver";

type State = {
  subPage: EdgeObserverSubPage;
  apiConnected: boolean;
  targetId: string | null;
  sessionId: string | null;
  frames: FrameRecord[];
  stages: PipelineStage[];
  artifacts: MeshArtifact[];
  meshQa: Record<string, unknown> | null;
  wsLog: string[];
  filterResult: Record<string, unknown> | null;
  setSubPage: (p: EdgeObserverSubPage) => void;
  setApiConnected: (v: boolean) => void;
  setTargetId: (id: string | null) => void;
  setSessionId: (id: string | null) => void;
  setFrames: (f: FrameRecord[]) => void;
  setStages: (s: PipelineStage[]) => void;
  setArtifacts: (a: MeshArtifact[]) => void;
  setMeshQa: (q: Record<string, unknown> | null) => void;
  addWsLog: (line: string) => void;
  setFilterResult: (r: Record<string, unknown> | null) => void;
  loadFixtureDefaults: () => void;
};

export const useEdgeObserverStore = create<State>((set) => ({
  subPage: "overview",
  apiConnected: false,
  targetId: String(pipelineFixtures.target.target_id),
  sessionId: String(pipelineFixtures.session_id),
  frames: [],
  stages: pipelineFixtures.stages as PipelineStage[],
  artifacts: [],
  meshQa: null,
  wsLog: [],
  filterResult: null,
  setSubPage: (subPage) => set({ subPage }),
  setApiConnected: (apiConnected) => set({ apiConnected }),
  setTargetId: (targetId) => set({ targetId }),
  setSessionId: (sessionId) => set({ sessionId }),
  setFrames: (frames) => set({ frames }),
  setStages: (stages) => set({ stages }),
  setArtifacts: (artifacts) => set({ artifacts }),
  setMeshQa: (meshQa) => set({ meshQa }),
  addWsLog: (line) => set((s) => ({ wsLog: [...s.wsLog.slice(-80), line] })),
  setFilterResult: (filterResult) => set({ filterResult }),
  loadFixtureDefaults: () =>
    set({
      targetId: String(pipelineFixtures.target.target_id),
      sessionId: String(pipelineFixtures.session_id),
      stages: pipelineFixtures.stages as PipelineStage[],
    }),
}));

export { pipelineFixtures };
