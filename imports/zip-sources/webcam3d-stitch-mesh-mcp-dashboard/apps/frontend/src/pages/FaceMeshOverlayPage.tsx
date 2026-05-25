import FaceMeshVideoOverlay from "../components/FaceMeshVideoOverlay";
import InstructionPanel from "../components/InstructionPanel";
import PageHeader from "../components/PageHeader";

export default function FaceMeshOverlayPage() {
  return (
    <>
      <PageHeader
        title="Face Mesh Overlay"
        subtitle="Overlay polygon mesh faces on top of live video, then select face regions directly on the canvas."
      />
      <div className="grid grid-cols-1 gap-4">
        <FaceMeshVideoOverlay />
        <InstructionPanel />
      </div>
    </>
  );
}
