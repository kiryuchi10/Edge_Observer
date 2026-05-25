import { Video, Maximize2, Box, CheckCircle, FileText, Terminal, ScanFace } from "lucide-react";

export type SidebarItem = "webcam" | "faceMesh" | "stitch" | "mesh" | "modeling" | "validation" | "docs";
type Item = SidebarItem;
type Props = { activeItem: Item; setActiveItem: (x: Item) => void; isRecording: boolean };

export default function Sidebar({ activeItem, setActiveItem, isRecording }: Props) {
  const items = [
    { id: "webcam" as Item, label: "Webcam", icon: Video },
    { id: "faceMesh" as Item, label: "Face Mesh", icon: ScanFace },
    { id: "stitch" as Item, label: "Stitch", icon: Maximize2 },
    { id: "mesh" as Item, label: "3D / Mesh", icon: Box },
    { id: "modeling" as Item, label: "MCP Commands", icon: Terminal },
    { id: "validation" as Item, label: "Validation", icon: CheckCircle },
    { id: "docs" as Item, label: "Documents", icon: FileText },
  ];
  return <aside className="w-64 shrink-0 border-r border-slate-800 bg-slate-950 p-5">
    <div className="mb-8 rounded-2xl bg-slate-900 p-4">
      <h1 className="text-xl font-bold text-white">Webcam3D Studio</h1>
      <p className="text-xs text-slate-400">Stitch • Mesh • MCP Modeling</p>
    </div>
    <nav className="space-y-2">
      {items.map(({ id, label, icon: Icon }) => <button key={id} onClick={() => setActiveItem(id)} className={`flex w-full items-center gap-3 rounded-xl px-4 py-3 text-left transition ${activeItem === id ? "bg-blue-600 text-white shadow-lg" : "text-slate-300 hover:bg-slate-900"}`}>
        <Icon size={18}/><span>{label}</span>
      </button>)}
    </nav>
    <div className={`mt-8 rounded-xl px-4 py-3 text-sm ${isRecording ? "bg-red-950 text-red-200" : "bg-slate-900 text-slate-400"}`}>
      <span className={`mr-2 inline-block h-3 w-3 rounded-full ${isRecording ? "animate-pulse bg-red-500" : "bg-slate-600"}`}/>
      {isRecording ? "RECORDING" : "IDLE"}
    </div>
  </aside>;
}
