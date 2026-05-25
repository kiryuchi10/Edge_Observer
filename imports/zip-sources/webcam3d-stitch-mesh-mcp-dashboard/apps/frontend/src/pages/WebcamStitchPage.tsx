import InstructionPanel from "../components/InstructionPanel";
import PageHeader from "../components/PageHeader";
import UploadPanel from "../components/UploadPanel";
import WebcamRecorder from "../components/WebcamRecorder";
import ReconstructionControlPanel from "../components/ReconstructionControlPanel";

export default function WebcamStitchPage() {
  return (
    <>
      <PageHeader title="Webcam / Stitch" subtitle="Capture or upload multi-angle videos, then extract frames for reconstruction." />
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <WebcamRecorder />
        <UploadPanel />
      </div>
      <div className="mt-4 grid grid-cols-1 gap-4 xl:grid-cols-2">
        <InstructionPanel />
        <ReconstructionControlPanel />
      </div>
    </>
  );
}
