type Props = {
  label: string;
  value: string | number;
  hint?: string;
  tone?: "ok" | "warn" | "neutral";
};

export default function KpiCard({ label, value, hint, tone = "neutral" }: Props) {
  const ring =
    tone === "ok" ? "border-emerald-500/40" : tone === "warn" ? "border-orange-500/40" : "border-amber-700/40";
  return (
    <div className={`rounded-xl border ${ring} bg-[#2a1d13]/90 p-4`}>
      <p className="text-xs uppercase tracking-wide text-amber-200/60">{label}</p>
      <p className="mt-1 text-2xl font-bold text-amber-50">{value}</p>
      {hint ? <p className="mt-1 text-xs text-amber-200/50">{hint}</p> : null}
    </div>
  );
}
