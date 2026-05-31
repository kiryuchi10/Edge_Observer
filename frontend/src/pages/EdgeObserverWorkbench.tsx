import { useCallback, useEffect, useState } from "react";
import { Search, Wifi, WifiOff } from "lucide-react";
import overviewPng from "@fixtures/neucon_demo_overview.png";
import { checkApiHealth } from "../api/client";
import DebugPanel from "../components/edge-observer/DebugPanel";
import EdgeObserverMeshPreview from "../components/edge-observer/EdgeObserverMeshPreview";
import EdgeObserverSubNav from "../components/edge-observer/EdgeObserverSubNav";
import KpiCard from "../components/edge-observer/KpiCard";
import OpsChatPanel from "../components/edge-observer/OpsChatPanel";
import StageTimeline from "../components/edge-observer/StageTimeline";
import OpenInBlenderButton from "../components/OpenInBlenderButton";
import { getFixtureFrames } from "../services/edgeObserver/frameApi";
import { listMeshArtifacts, getMeshQa, filterMesh, meshDownloadUrl } from "../services/edgeObserver/meshApi";
import { startReconstructionWithFallback } from "../services/edgeObserver/reconstructionApi";
import { runSegmentationWithFallback } from "../services/edgeObserver/segmentationApi";
import { createSelectionWithFallback } from "../services/edgeObserver/selectionApi";
import { connectReconstructionWs } from "../services/edgeObserver/websocketClient";
import { pipelineFixtures, useEdgeObserverStore } from "../store/edgeObserverStore";
import type { EdgeObserverSubPage } from "../types/edgeObserver";

export default function EdgeObserverWorkbench() {
  const {
    subPage,
    setSubPage,
    apiConnected,
    setApiConnected,
    targetId,
    setTargetId,
    sessionId,
    setSessionId,
    frames,
    setFrames,
    stages,
    setStages,
    artifacts,
    setArtifacts,
    meshQa,
    setMeshQa,
    wsLog,
    addWsLog,
    filterResult,
    setFilterResult,
  } = useEdgeObserverStore();

  const [search, setSearch] = useState("");
  const [selectedMask, setSelectedMask] = useState<string | null>("mask_fixture_001");
  const [busy, setBusy] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);

  const refresh = useCallback(async () => {
    const health = await checkApiHealth();
    setApiConnected(health.ok);
    setFrames(getFixtureFrames());
    const arts = await listMeshArtifacts();
    setArtifacts(arts.artifacts);
    const qa = await getMeshQa("mesh_000");
    setMeshQa(qa);
  }, [setApiConnected, setFrames, setArtifacts, setMeshQa]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((v) => !v);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  async function confirmTarget() {
    setBusy(true);
    try {
      const seg = await runSegmentationWithFallback("frame_001", "face");
      const mask = seg.masks[0];
      const sel = await createSelectionWithFallback("frame_001", mask.mask_id, "selected_face");
      setTargetId(sel.target_id);
      setSelectedMask(mask.mask_id);
    } finally {
      setBusy(false);
    }
  }

  async function runReconstruction() {
    if (!targetId) return;
    setBusy(true);
    try {
      const res = await startReconstructionWithFallback(targetId);
      setSessionId(res.session_id);
      if (res.stages) setStages(res.stages);
      const ws = connectReconstructionWs(res.session_id, (m) => {
        addWsLog(`${m.stage ?? "?"} ${m.progress ?? 0}%`);
      });
      if (ws) ws.onopen = () => addWsLog("WebSocket connected");
      setTimeout(() => ws?.close(), 8000);
    } finally {
      setBusy(false);
    }
  }

  async function runFilter() {
    setBusy(true);
    try {
      const r = await filterMesh("mesh_000", 2);
      setFilterResult(r);
    } catch {
      setFilterResult({ status: "error", message: "Backend offline — use fixture stats only" });
    } finally {
      setBusy(false);
    }
  }

  const accepted = frames.filter((f) => f.decision === "accepted");
  const rejected = frames.filter((f) => f.decision === "rejected");
  const meshUrl = artifacts[0]?.download_url || null;

  function renderPage() {
    switch (subPage) {
      case "overview":
        return (
          <div className="grid grid-cols-12 gap-4">
            <div className="col-span-12 grid grid-cols-2 gap-3 md:grid-cols-4">
              <KpiCard label="Accepted frames" value={accepted.length} tone="ok" />
              <KpiCard label="Rejected frames" value={rejected.length} tone="warn" />
              <KpiCard label="Target quality" value={`${pipelineFixtures.target.quality_score}%`} />
              <KpiCard label="Mesh QA score" value={String(meshQa?.quality_score ?? 76)} />
            </div>
            <div className="col-span-12 md:col-span-7">
              <img src={overviewPng} alt="NeuralRecon demo overview" className="w-full rounded-xl border border-amber-800/40" />
              <p className="mt-2 text-xs text-amber-200/60">Fixture reference — poses → 3D reconstruction pipeline</p>
            </div>
            <div className="col-span-12 md:col-span-5">
              <StageTimeline stages={stages.slice(0, 5)} />
            </div>
            <DebugPanel>
              <pre className="overflow-x-auto">{JSON.stringify(pipelineFixtures.target, null, 2)}</pre>
            </DebugPanel>
          </div>
        );

      case "live-select":
        return (
          <div className="grid grid-cols-12 gap-4">
            <div className="col-span-12 lg:col-span-7">
              <div className="relative aspect-video rounded-xl border border-amber-700/40 bg-[#0a0806]">
                <div className="absolute inset-0 flex items-center justify-center text-amber-200/40">Mock camera / fixture mode</div>
                <div
                  className="absolute cursor-pointer rounded-lg border-2 border-orange-400 bg-orange-500/20"
                  style={{ left: 120, top: 80, width: 180, height: 200 }}
                  onClick={() => setSelectedMask("mask_fixture_001")}
                  title="Click face mask"
                />
              </div>
              <p className="mt-2 text-xs text-amber-200/60">Click mask region to select target (fixture bbox)</p>
            </div>
            <div className="col-span-12 space-y-3 lg:col-span-5">
              <KpiCard label="Mask confidence" value="0.91" />
              <KpiCard label="Selected mask" value={selectedMask ?? "none"} />
              <button
                type="button"
                disabled={busy}
                onClick={confirmTarget}
                className="w-full rounded-xl bg-orange-500 py-3 font-semibold text-white disabled:opacity-50"
              >
                Confirm target
              </button>
              <p className="text-xs text-amber-200/60">Target: {targetId ?? "—"}</p>
            </div>
            <DebugPanel>
              <ul className="space-y-1">
                {frames.map((f) => (
                  <li key={f.frame_id}>
                    {f.frame_id}: {f.decision} blur={f.blur_score.toFixed(0)}
                  </li>
                ))}
              </ul>
            </DebugPanel>
          </div>
        );

      case "recon-lab":
        return (
          <div className="grid grid-cols-12 gap-4">
            <div className="col-span-12 lg:col-span-4 space-y-3">
              <button
                type="button"
                disabled={busy || !targetId}
                onClick={runReconstruction}
                className="w-full rounded-xl bg-orange-500 py-3 font-semibold text-white disabled:opacity-50"
              >
                Start reconstruction (demo)
              </button>
              <KpiCard label="Session" value={sessionId ?? "—"} />
              <StageTimeline stages={stages} />
            </div>
            <div className="col-span-12 lg:col-span-4">
              <h3 className="mb-2 text-sm font-semibold text-amber-100">Accepted views</h3>
              <ul className="space-y-1 text-xs">{accepted.map((f) => <li key={f.frame_id} className="text-emerald-300">{f.frame_id}</li>)}</ul>
              <h3 className="mb-2 mt-4 text-sm font-semibold text-amber-100">Rejected</h3>
              <ul className="space-y-1 text-xs">{rejected.map((f) => <li key={f.frame_id} className="text-orange-300">{f.frame_id}: {f.reject_reason}</li>)}</ul>
            </div>
            <div className="col-span-12 lg:col-span-4">
              <OpsChatPanel />
            </div>
            <DebugPanel>
              <pre className="max-h-40 overflow-auto">{wsLog.join("\n") || "No WS events yet"}</pre>
            </DebugPanel>
          </div>
        );

      case "atlas":
        return (
          <div className="grid grid-cols-12 gap-4">
            <div className="col-span-12 md:col-span-6">
              <h3 className="mb-2 text-sm font-semibold">2D atlas tiles (fixture)</h3>
              <div className="grid grid-cols-3 gap-2">
                {pipelineFixtures.overlap_graph.nodes.slice(0, 9).map((v) => (
                  <div key={v} className="flex h-20 items-center justify-center rounded-lg border border-amber-700/40 bg-[#2a1d13] text-xs">
                    {v}
                  </div>
                ))}
              </div>
            </div>
            <div className="col-span-12 md:col-span-6">
              <h3 className="mb-2 text-sm font-semibold">Overlap graph</h3>
              <ul className="space-y-1 text-xs">
                {pipelineFixtures.overlap_graph.edges.map((e, i) => (
                  <li key={i}>{e.a} ↔ {e.b} features={e.shared_feature_count} plane={e.plane_agreement}</li>
                ))}
              </ul>
              <p className="mt-3 text-sm text-orange-300">Pruned: {pipelineFixtures.overlap_graph.pruned_views.join(", ")}</p>
            </div>
            <DebugPanel>{pipelineFixtures.overlap_graph.prune_reason}</DebugPanel>
          </div>
        );

      case "mesh-qa":
        return (
          <div className="grid grid-cols-12 gap-4">
            <div className="col-span-12 lg:col-span-5">
              <EdgeObserverMeshPreview meshUrl={meshUrl} label={meshUrl ? "Live mesh" : "Fixture placeholder (copy mesh to data/meshes/fixtures/)"} />
            </div>
            <div className="col-span-12 lg:col-span-4 space-y-3">
              <KpiCard label="Vertices" value={String(meshQa?.vertices ?? 5421)} />
              <KpiCard label="Faces" value={String(meshQa?.faces ?? 10625)} />
              <KpiCard label="Quality" value={String(meshQa?.quality_score ?? 76)} />
              <KpiCard label="Bumpiness" value={String(meshQa?.bumpiness_score ?? 12.5)} tone="warn" />
              <KpiCard label="Components" value={String(meshQa?.connected_components ?? 3)} />
              <button type="button" disabled={busy} onClick={runFilter} className="w-full rounded-xl border border-amber-600 py-2 text-sm text-amber-100">
                Run overlap filter
              </button>
            </div>
            <div className="col-span-12 lg:col-span-3">
              {filterResult ? (
                <pre className="max-h-64 overflow-auto rounded-lg bg-[#120d08] p-2 text-xs">{JSON.stringify(filterResult, null, 2)}</pre>
              ) : null}
            </div>
            <DebugPanel>
              <pre>{JSON.stringify(meshQa, null, 2)}</pre>
            </DebugPanel>
          </div>
        );

      case "blender":
        return (
          <div className="grid grid-cols-12 gap-4">
            <div className="col-span-12 md:col-span-6 space-y-4">
              <p className="text-sm text-amber-200/80">Export formats: OBJ / PLY / STL / GLB (local fixture or API download)</p>
              <OpenInBlenderButton meshUrl={meshUrl || meshDownloadUrl("mesh_000", "obj")} label="Open in Blender" />
              <ul className="text-xs text-amber-200/60">
                {artifacts.map((a) => (
                  <li key={a.mesh_id}>{a.format.toUpperCase()} — {a.vertices}v / {a.faces}f ({a.source})</li>
                ))}
              </ul>
            </div>
            <DebugPanel title="Blender command debug">
              POST /api/blender/open with meshUrl={meshDownloadUrl("mesh_000", "obj")}
            </DebugPanel>
          </div>
        );

      case "debug":
        return (
          <div className="space-y-4 text-xs">
            <h3 className="text-sm font-semibold text-amber-100">API map</h3>
            <ul className="grid gap-1 md:grid-cols-2">
              {[
                "POST /api/segmentation/run",
                "POST /api/selection/create",
                "POST /api/reconstruction/start-selected",
                "GET /api/mesh/artifacts",
                "GET /api/mesh/qa/{id}",
                "POST /api/mesh/filter/{id}",
                "WS /api/ws/pipeline/{sessionId}",
              ].map((ep) => (
                <li key={ep} className="rounded bg-[#1f150e] px-2 py-1 font-mono">{ep}</li>
              ))}
            </ul>
            <DebugPanel defaultOpen>
              <pre className="max-h-96 overflow-auto">{JSON.stringify({ pipelineFixtures, frames, wsLog }, null, 2)}</pre>
            </DebugPanel>
          </div>
        );

      case "sessions":
        return (
          <table className="w-full text-left text-sm">
            <thead className="text-amber-200/60">
              <tr><th className="p-2">Session</th><th>Target</th><th>Status</th></tr>
            </thead>
            <tbody>
              <tr className="border-t border-amber-900/40">
                <td className="p-2 font-mono text-xs">{sessionId}</td>
                <td>{targetId}</td>
                <td className="text-emerald-400">fixture/demo</td>
              </tr>
            </tbody>
          </table>
        );

      case "artifacts":
        return (
          <ul className="space-y-2">
            {pipelineFixtures.artifacts.map((a) => (
              <li key={a.format} className="rounded-lg border border-amber-800/40 p-3 text-sm">
                {a.format} — {a.path_local} {a.gitignored ? "(local only)" : ""}
              </li>
            ))}
            {artifacts.map((a) => (
              <li key={a.mesh_id} className="rounded-lg border border-amber-800/40 p-3 text-sm">
                {a.mesh_id}: {a.vertices}v {a.faces}f — {a.source}
              </li>
            ))}
          </ul>
        );

      case "prompts":
        return (
          <div className="space-y-3 text-sm">
            <p className="text-amber-200/80">Copy into Claude/Cursor:</p>
            <pre className="rounded-lg bg-[#120d08] p-3 text-xs whitespace-pre-wrap">{`Read docs/claude/00_EDGE_OBSERVER_CLAUDE_MASTER.md
Execute WIS-04 overlap pruning + WIS-05 NeuralRecon
Fixtures: fixtures/edge_observer/`}</pre>
            <pre className="rounded-lg bg-[#120d08] p-3 text-xs whitespace-pre-wrap">{`docs/claude/prompts/PHASE0_FIXTURE_UI.md — dashboard (this UI)
docs/claude/WIS/WIS-04_OVERLAP_GRAPH_PRUNING.md`}</pre>
          </div>
        );

      default:
        return null;
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-amber-700/40 bg-[#2a1d13]/80 p-4">
        <div className="flex items-center gap-2 text-sm">
          {apiConnected ? <Wifi className="text-emerald-400" size={18} /> : <WifiOff className="text-orange-400" size={18} />}
          <span>{apiConnected ? "Backend :8000" : "Fixture fallback"}</span>
        </div>
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-2.5 text-amber-200/40" size={14} />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search pages… (Ctrl+K palette)"
            className="w-full rounded-lg border border-amber-800/50 bg-[#120d08] py-2 pl-9 pr-3 text-sm text-amber-50"
          />
        </div>
        {paletteOpen ? (
          <div className="fixed inset-0 z-50 flex items-start justify-center bg-black/60 pt-24">
            <div className="w-full max-w-md rounded-xl border border-amber-600 bg-[#1a120c] p-4 shadow-xl">
              <p className="mb-2 text-sm font-semibold">Command palette</p>
              {(["live-select", "recon-lab", "mesh-qa", "debug"] as EdgeObserverSubPage[]).map((p) => (
                <button key={p} type="button" className="block w-full rounded px-2 py-2 text-left text-sm hover:bg-[#2a1d13]" onClick={() => { setSubPage(p); setPaletteOpen(false); }}>
                  Go → {p}
                </button>
              ))}
              <button type="button" className="mt-2 text-xs text-amber-200/60" onClick={() => setPaletteOpen(false)}>Close (Esc)</button>
            </div>
          </div>
        ) : null}
      </div>

      <EdgeObserverSubNav active={subPage} onChange={setSubPage} filter={search} />
      {renderPage()}
    </div>
  );
}
