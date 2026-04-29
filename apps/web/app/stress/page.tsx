import { PageHeader } from "@/components/page-header";
import { Panel } from "@/components/panel";
import { ProgressMeter } from "@/components/progress-meter";
import { getLatestAnalysis } from "@/lib/server-data";

export default async function StressPage() {
  const analysis = await getLatestAnalysis();
  return (
    <div>
      <PageHeader eyebrow="Stress Analytics" title="Confidence-aware stress review" description="Surface stress score, state, and reasoning from normalized HRV with fast visual interpretation for demo and adoption contexts." />
      <div className="grid gap-6 xl:grid-cols-[0.85fr_1.15fr]">
        <Panel>
          {analysis ? <><div className="text-sm text-slate-400">Stress score</div><div className="mt-3 text-5xl font-semibold text-cyan-300">{analysis.stress.score}</div><div className="mt-2 text-lg capitalize text-white">{analysis.stress.state}</div><div className="mt-6"><ProgressMeter value={analysis.stress.score} label="Stress score" tone="cyan" /></div></> : <p className="text-sm text-slate-400">No recent analysis yet.</p>}
        </Panel>
        <Panel>
          <h2 className="text-2xl font-semibold">Reasoning</h2>
          <ul className="mt-5 space-y-3 text-sm text-slate-300">{(analysis?.stress.reasoning ?? ["Stress reasoning appears after analysis."]).map((reason) => <li key={reason}>• {reason}</li>)}</ul>
        </Panel>
      </div>
    </div>
  );
}
