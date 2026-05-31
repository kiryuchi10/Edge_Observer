import { Video, Maximize2, Box, CheckCircle, FileText, Terminal, ScanFace, Radar } from "lucide-react";

export type SidebarItem = "webcam" | "faceMesh" | "edgeObserver" | "stitch" | "mesh" | "modeling" | "validation" | "docs";
type Item = SidebarItem;
type Props = { activeItem: Item; setActiveItem: (x: Item) => void; isRecording: boolean };

export default function Sidebar({ activeItem, setActiveItem, isRecording }: Props) {
  const items = [
    { id: "webcam" as Item, label: "Webcam", icon: Video },
    { id: "faceMesh" as Item, label: "Face Mesh", icon: ScanFace },
    { id: "edgeObserver" as Item, label: "Edge Observer 3D", icon: Radar },
    { id: "stitch" as Item, label: "Stitch", icon: Maximize2 },
    { id: "mesh" as Item, label: "3D / Mesh", icon: Box },
    { id: "modeling" as Item, label: "MCP Commands", icon: Terminal },
    { id: "validation" as Item, label: "Validation", icon: CheckCircle },
    { id: "docs" as Item, label: "Documents", icon: FileText },
  ];
  return <aside className="w-64 shrink-0 border-r border-amber-800/40 bg-[#1a120c] p-5">
    <div className="mb-8 rounded-2xl border border-amber-700/40 bg-gradient-to-br from-[#2f1f13] to-[#3f2a19] p-4">
      <h1 className="text-xl font-bold text-amber-100">Webcam3D Studio</h1>
      <p className="text-xs text-amber-200/70">Stitch • Mesh • MCP Modeling</p>
    </div>
    <nav className="space-y-2">
      {items.map(({ id, label, icon: Icon }) => <button key={id} onClick={() => setActiveItem(id)} className={`flex w-full items-center gap-3 rounded-xl px-4 py-3 text-left transition ${activeItem === id ? "bg-gradient-to-r from-orange-500 to-amber-500 text-white shadow-lg shadow-orange-900/40" : "text-amber-100/80 hover:bg-[#2a1d13]"}`}>
        <Icon size={18}/><span>{label}</span>
      </button>)}
    </nav>
    <div className={`mt-8 rounded-xl px-4 py-3 text-sm ${isRecording ? "border border-red-500/50 bg-red-950/70 text-red-200" : "border border-amber-700/30 bg-[#2c1d12] text-amber-200/70"}`}>
      <span className={`mr-2 inline-block h-3 w-3 rounded-full ${isRecording ? "animate-pulse bg-red-500" : "bg-amber-500/70"}`}/>
      {isRecording ? "RECORDING" : "IDLE"}
    </div>
  </aside>;
}
