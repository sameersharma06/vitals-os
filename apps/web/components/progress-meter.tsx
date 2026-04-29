export function ProgressMeter({ value, label, tone = "cyan" }: { value: number; label: string; tone?: "cyan" | "emerald" | "amber" | "rose" }) {
  const pct = Math.max(0, Math.min(100, value));
  const toneMap = {
    cyan: "from-cyan-400 to-blue-500",
    emerald: "from-emerald-400 to-teal-500",
    amber: "from-amber-400 to-orange-500",
    rose: "from-rose-400 to-pink-500",
  } as const;
  return (
    <div>
      <div className="mb-2 flex items-center justify-between text-sm text-slate-300"><span>{label}</span><span>{pct.toFixed(0)}%</span></div>
      <div className="h-3 rounded-full bg-white/10">
        <div className={`h-3 rounded-full bg-gradient-to-r ${toneMap[tone]}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
