import PageHeader from "../components/PageHeader";

export default function DocumentsPage() {
  const commands = [
    "make circle radius 2",
    "make cube size 1.5",
    "make box width 1 height 2 depth 3",
    "make cylinder radius 1 height 3",
    "make sphere radius 1",
    "make ring radius 2 tube 0.15",
  ];

  return (
    <>
      <PageHeader title="Documents" subtitle="MCP command examples, math notes, and Blender/SolidWorks workflow." />
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="text-lg font-bold text-white">MCP commands</h2>
          <div className="mt-3 space-y-2">
            {commands.map((c) => <code key={c} className="block rounded-lg bg-slate-950 p-2 text-blue-200">{c}</code>)}
          </div>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="text-lg font-bold text-white">CAD workflow</h2>
          <p className="mt-2 text-sm text-slate-300">
            Webcam reconstruction creates triangle meshes, not native parametric CAD.
            Recommended path: OBJ/STL/PLY → Blender cleanup → FreeCAD/Rhino STEP/IGES → SolidWorks.
          </p>
          <div className="mt-4 rounded-xl bg-slate-950 p-3 text-sm text-slate-400">
            NURBS surface: S(u,v)=ΣᵢΣⱼ Nᵢ,p(u)Nⱼ,q(v)Pᵢⱼ.
          </div>
        </div>
      </div>
    </>
  );
}
