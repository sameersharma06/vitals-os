import { Badge } from "@/components/badge";
import { Panel } from "@/components/panel";
import type { AnalysisHistoryItem } from "@/lib/server-data";

function relativeTime(timestamp: string) {
  const diffMs = Date.now() - new Date(timestamp).getTime();
  const diffMinutes = Math.max(0, Math.floor(diffMs / 60000));
  if (diffMinutes < 1) return "Just now";
  if (diffMinutes < 60) return `${diffMinutes} min ago`;
  const diffHours = Math.floor(diffMinutes / 60);
  if (diffHours < 24) return `${diffHours} hr ago`;
  return `${Math.floor(diffHours / 24)} day ago`;
}

function afibTone(probability: number) {
  if (probability >= 70) return "rose" as const;
  if (probability >= 40) return "amber" as const;
  return "emerald" as const;
}

function trustTone(level: string) {
  if (level === "high") return "emerald" as const;
  if (level === "moderate") return "amber" as const;
  return "rose" as const;
}

export function RecentAnalyses({ history }: { history: AnalysisHistoryItem[] }) {
  return (
    <Panel>
      <div className="flex items-end justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold">Recent Analyses</h2>
          <p className="mt-2 text-sm text-slate-400">Latest cardiovascular insights processed by the system</p>
        </div>
      </div>
      {history.length === 0 ? (
        <div className="mt-6 rounded-[24px] border border-dashed border-white/10 bg-black/20 p-6 text-sm text-slate-400">
          Run your first analysis to see results here.
        </div>
      ) : (
        <div className="mt-6 overflow-hidden rounded-[24px] border border-white/10 bg-black/20">
          <div className="grid grid-cols-[1.2fr_0.8fr_0.9fr_0.9fr_0.9fr] gap-4 border-b border-white/10 px-5 py-4 text-xs uppercase tracking-[0.25em] text-slate-500">
            <span>Time</span>
            <span>Heart Rate</span>
            <span>AFib Risk</span>
            <span>Stress</span>
            <span>Trust</span>
          </div>
          <div className="divide-y divide-white/10">
            {history.map((item) => (
              <div key={`${item.timestamp}-${item.heart_rate}`} className="grid grid-cols-[1.2fr_0.8fr_0.9fr_0.9fr_0.9fr] items-center gap-4 px-5 py-4 text-sm text-slate-200">
                <div>
                  <div>{relativeTime(item.timestamp)}</div>
                  <div className="mt-1 text-xs text-slate-500">{new Date(item.timestamp).toLocaleString()}</div>
                </div>
                <div>{item.heart_rate.toFixed(0)} bpm</div>
                <div><Badge tone={afibTone(item.afib_probability)}>{item.afib_probability.toFixed(0)}%</Badge></div>
                <div>{item.stress_score.toFixed(0)} • {item.stress_state}</div>
                <div><Badge tone={trustTone(item.trust_level)}>{item.trust_level}</Badge></div>
              </div>
            ))}
          </div>
        </div>
      )}
    </Panel>
  );
}
