import FaceMeshVideoOverlay from "../components/FaceMeshVideoOverlay";
import FaceMeshWhyBanner from "../components/FaceMeshWhyBanner";
import MeshViewer3D from "../components/MeshViewer3D";
import OpenInBlenderButton from "../components/OpenInBlenderButton";
import { usePipelineStore } from "../store/pipelineStore";

export default function FaceMeshOverlayPage() {
  const { meshUrl, projectId, videoId } = usePipelineStore();

  return (
    <div className="space-y-4">
      <FaceMeshWhyBanner />
      <FaceMeshVideoOverlay />
      {meshUrl ? (
        <section>
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-lg font-semibold text-white">Generated face mesh preview</h3>
            <OpenInBlenderButton meshUrl={meshUrl} projectId={projectId} videoId={videoId} />
          </div>
          <p className="mb-2 text-xs text-slate-400">
            Colored fragments = separate extruded regions. In Blender you can merge, sculpt, and add a skin material.
          </p>
          <MeshViewer3D />
        </section>
      ) : null}
    </div>
  );
}
