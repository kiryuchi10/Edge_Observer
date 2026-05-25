export default function InstructionPanel() {
  const tips = [
    "물체 주변을 천천히 180–360도로 이동하며 촬영하세요.",
    "강한 역광, 반사체, 투명한 물체는 reconstruction 실패 확률이 높습니다.",
    "정확한 치수가 필요하면 ArUco marker나 알려진 길이의 기준 물체가 필요합니다.",
    "MCP 명령 콘솔에서는 make cube, make cylinder 같은 primitive를 즉시 생성할 수 있습니다.",
  ];

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
      <h2 className="mb-3 text-lg font-bold text-white">Quick guide</h2>
      <ul className="space-y-2 text-sm text-slate-300">
        {tips.map((tip) => (
          <li key={tip} className="flex gap-2">
            <span className="text-blue-400">•</span>
            <span>{tip}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
