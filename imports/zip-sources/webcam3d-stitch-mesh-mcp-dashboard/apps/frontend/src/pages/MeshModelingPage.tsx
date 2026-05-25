import ControlPanel from "../components/ControlPanel";
import MeshViewer3D from "../components/MeshViewer3D";
import PageHeader from "../components/PageHeader";

export default function MeshModelingPage() {
  return (
    <>
      <PageHeader title="3D / Mesh Modeling" subtitle="Preview reconstructed meshes, upload existing OBJ/STL/PLY, or generate primitives through MCP commands." />
      <div className="grid grid-cols-1 gap-4 2xl:grid-cols-[1fr_420px]">
        <MeshViewer3D />
        <ControlPanel />
      </div>
    </>
  );
}
