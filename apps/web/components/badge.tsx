export function Badge({ children, tone = "slate" }: { children: React.ReactNode; tone?: "slate" | "emerald" | "amber" | "rose" | "cyan" }) {
  const classes = {
    slate: "border-white/10 bg-white/[0.04] text-slate-200",
    emerald: "border-emerald-400/20 bg-emerald-500/10 text-emerald-300",
    amber: "border-amber-400/20 bg-amber-500/10 text-amber-300",
    rose: "border-rose-400/20 bg-rose-500/10 text-rose-300",
    cyan: "border-cyan-400/20 bg-cyan-500/10 text-cyan-300",
  } as const;
  return <span className={`inline-flex rounded-full border px-3 py-1 text-xs font-medium ${classes[tone]}`}>{children}</span>;
}
