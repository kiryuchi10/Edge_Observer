import { QUICK_COMMANDS } from "../config/pipelineDefaults";
import { useMCPModeling } from "../hooks/useMCPModeling";
import { usePipelineStore } from "../store/pipelineStore";

export default function MCPCommandConsole() {
  const { command, setCommand, history, run, uploadExistingMesh } = useMCPModeling();
  const { addLog } = usePipelineStore();

  async function onFile(file?: File | null) {
    if (!file) return;
    try {
      await uploadExistingMesh(file);
    } catch (e) {
      addLog("error", e instanceof Error ? e.message : "Mesh upload failed.");
    }
  }

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
      <h2 className="text-lg font-bold text-white">MCP 3D command console</h2>
      <p className="mt-1 text-sm text-slate-400">
        Command → parser → Open3D primitive → OBJ/STL/PLY → viewer.
      </p>

      <div className="mt-4 flex gap-2">
        <input
          value={command}
          onChange={(e) => setCommand(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && run()}
          className="flex-1 rounded-xl bg-slate-950 px-3 py-2 text-white outline-none ring-1 ring-slate-700 focus:ring-blue-500"
          placeholder="make cylinder radius 1 height 3"
        />
        <button onClick={() => run()} className="rounded-xl bg-blue-600 px-4 py-2 font-semibold text-white">
          Run
        </button>
      </div>

      <div className="mt-3 flex flex-wrap gap-2">
        {QUICK_COMMANDS.map((cmd) => (
          <button key={cmd} onClick={() => { setCommand(cmd); run(cmd); }}
            className="rounded-full bg-slate-800 px-3 py-1 text-xs text-slate-200 hover:bg-slate-700">
            {cmd}
          </button>
        ))}
      </div>

      <label className="mt-4 block rounded-xl border border-dashed border-slate-700 p-4 text-center text-sm text-slate-400 hover:border-blue-500">
        Upload existing OBJ / PLY / STL
        <input type="file" accept=".obj,.ply,.stl" hidden onChange={(e) => onFile(e.target.files?.[0])} />
      </label>

      {history.length > 0 && (
        <div className="mt-4">
          <div className="mb-2 text-sm font-semibold text-slate-300">History</div>
          <div className="max-h-32 overflow-auto rounded-xl bg-slate-950 p-2 text-xs text-slate-400">
            {history.map((h, i) => <button key={`${h}-${i}`} onClick={() => setCommand(h)} className="block w-full truncate rounded px-2 py-1 text-left hover:bg-slate-800">{h}</button>)}
          </div>
        </div>
      )}
    </div>
  );
}
