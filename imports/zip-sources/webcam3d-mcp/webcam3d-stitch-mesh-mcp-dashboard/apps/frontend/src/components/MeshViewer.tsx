type Props = {
  hasResult: boolean;
};

export default function MeshViewer({ hasResult }: Props) {
  return (
    <div className="rounded-2xl border border-slate-700 bg-slate-900 p-4">
      <h2 className="mb-3 text-lg font-semibold text-white">Mesh Viewer</h2>

      <div className="flex aspect-video items-center justify-center rounded-xl border border-dashed border-slate-600 bg-slate-950 p-4 text-center text-sm text-slate-400">
        {hasResult ? (
          <div>
            <p className="font-semibold text-green-400">Mesh generated.</p>
            <p>Download OBJ/PLY/STL and open it in Blender first.</p>
            <p className="mt-2 text-xs">
              TODO: Add three.js OBJLoader/PLYLoader preview here.
            </p>
          </div>
        ) : (
          <div>
            <p>3D preview placeholder</p>
            <p className="mt-2 text-xs">
              목적: reconstruction 결과를 시각적으로 검토하는 패널.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
