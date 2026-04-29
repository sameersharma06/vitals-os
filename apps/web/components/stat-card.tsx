import { Panel } from "@/components/panel";

export function StatCard({ label, value, tone = "cyan", detail }: { label: string; value: string; tone?: "cyan" | "emerald" | "amber" | "rose"; detail: string }) {
  const toneMap = {
    cyan: "text-cyan-300",
    emerald: "text-emerald-300",
    amber: "text-amber-300",
    rose: "text-rose-300",
  } as const;
  return (
    <Panel>
      <p className="text-sm text-slate-400">{label}</p>
      <div className={`mt-3 text-4xl font-semibold ${toneMap[tone]}`}>{value}</div>
      <p className="mt-3 text-sm leading-6 text-slate-300">{detail}</p>
    </Panel>
  );
}
