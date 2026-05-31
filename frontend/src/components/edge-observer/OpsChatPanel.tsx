import { useState } from "react";
import { MessageCircle } from "lucide-react";

const REPLIES: Record<string, string> = {
  blur: "Rejected frames have blur_score < 100. Check Live Select → frame list.",
  overlap: "Views view_4/view_5 were pruned: insufficient feature/plane overlap.",
  bumpy: "Run Mesh Filter (min_support=2) then dot-surface Poisson + Taubin smooth.",
  blender: "Set BLENDER_EXECUTABLE in .env, then use Blender Export page.",
  default: "Try: 'blur', 'overlap', 'bumpy', or 'blender'.",
};

export default function OpsChatPanel() {
  const [input, setInput] = useState("");
  const [log, setLog] = useState<string[]>(["Edge Observer ops assistant (rule-based mock)."]);

  function send() {
    const q = input.trim().toLowerCase();
    if (!q) return;
    let reply = REPLIES.default;
    for (const k of Object.keys(REPLIES)) {
      if (k !== "default" && q.includes(k)) reply = REPLIES[k];
    }
    setLog((l) => [...l, `You: ${input}`, `Ops: ${reply}`]);
    setInput("");
  }

  return (
    <div className="rounded-xl border border-amber-700/40 bg-[#1a120c] p-4">
      <div className="mb-2 flex items-center gap-2 text-sm font-semibold text-amber-100">
        <MessageCircle size={16} /> Ops Chat
      </div>
      <div className="mb-2 max-h-32 overflow-y-auto text-xs text-amber-200/70">
        {log.map((line, i) => (
          <p key={i}>{line}</p>
        ))}
      </div>
      <div className="flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
          placeholder="Why is reconstruction failing?"
          className="flex-1 rounded-lg border border-amber-800/50 bg-[#120d08] px-3 py-2 text-xs text-amber-50"
        />
        <button type="button" onClick={send} className="rounded-lg bg-orange-600 px-3 py-2 text-xs text-white">
          Ask
        </button>
      </div>
    </div>
  );
}
