import ReconstructionControlPanel from "./ReconstructionControlPanel";
import MCPCommandConsole from "./MCPCommandConsole";
import DownloadPanel from "./DownloadPanel";

export default function ControlPanel() {
  return (
    <div className="space-y-4">
      <ReconstructionControlPanel />
      <MCPCommandConsole />
      <DownloadPanel />
    </div>
  );
}
