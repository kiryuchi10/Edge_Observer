type Props = {
  logs: string[];
};

export default function LogPanel({ logs }: Props) {
  return (
    <div className="rounded-2xl border border-slate-700 bg-slate-900 p-4">
      <h2 className="mb-3 text-lg font-semibold text-white">Pipeline Logs</h2>
      <div className="max-h-48 overflow-auto rounded-xl bg-black p-3 font-mono text-xs text-green-300">
        {logs.length === 0 ? (
          <p className="text-slate-500">No logs yet.</p>
        ) : (
          logs.map((log, idx) => <p key={idx}>$ {log}</p>)
        )}
      </div>
    </div>
  );
}
