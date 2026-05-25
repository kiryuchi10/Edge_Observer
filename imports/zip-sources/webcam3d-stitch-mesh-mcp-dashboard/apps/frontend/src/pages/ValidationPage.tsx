import PageHeader from "../components/PageHeader";
import { usePipelineStore } from "../store/pipelineStore";

export default function ValidationPage() {
  const { metrics } = usePipelineStore();
  const recommendations = [
    "If matches are low, use SIFT and add texture/markers.",
    "If point cloud is sparse, capture more overlapping views.",
    "If scale is wrong, use an ArUco marker or known-size reference.",
    "If SolidWorks import is poor, clean/decimate mesh in Blender or FreeCAD first.",
  ];

  return (
    <>
      <PageHeader title="Validation" subtitle="Quality score and actionable diagnostics for reconstruction results." />
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="text-lg font-bold text-white">Quality grade</h2>
          <div className="mt-4 text-6xl font-black text-blue-300">{metrics.quality_grade || "-"}</div>
          <p className="mt-3 text-sm text-slate-400">
            TODO backend: /api/validation/:video_id computes inlier ratio, point density, mesh complexity, normal consistency, and bounding box sanity.
          </p>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="text-lg font-bold text-white">Recommendations</h2>
          <ul className="mt-3 space-y-2 text-sm text-slate-300">
            {recommendations.map((r) => <li key={r}>• {r}</li>)}
          </ul>
        </div>
      </div>
    </>
  );
}
