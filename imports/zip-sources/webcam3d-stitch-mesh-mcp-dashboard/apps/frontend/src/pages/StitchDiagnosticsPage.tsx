import PageHeader from "../components/PageHeader";
import MetricsPanel from "../components/MetricsPanel";

export default function StitchDiagnosticsPage() {
  return (
    <>
      <PageHeader title="Stitch diagnostics" subtitle="Feature matching quality, RANSAC inliers, and future match preview page." />
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <MetricsPanel />
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="text-lg font-bold text-white">Match preview TODO</h2>
          <p className="mt-2 text-sm text-slate-400">
            Next backend endpoint: POST /api/process/match-features.
            It should return keypoints, raw matches, good matches, inliers, and a drawMatches preview image.
          </p>
          <div className="mt-4 rounded-xl bg-slate-950 p-4 text-sm text-slate-400">
            Math: x₂ᵀ F x₁ = 0. RANSAC removes matches that do not satisfy epipolar geometry.
          </div>
        </div>
      </div>
    </>
  );
}
