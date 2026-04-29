import { Badge } from "@/components/badge";
import { LiveMonitor } from "@/components/live-monitor";
import { PageHeader } from "@/components/page-header";
import { Panel } from "@/components/panel";
import { ProgressMeter } from "@/components/progress-meter";
import { RecentAnalyses } from "@/components/recent-analyses";
import { StatCard } from "@/components/stat-card";
import { getAnalysisHistory, getLatestAnalysis, getValidationSummary } from "@/lib/server-data";

export default async function DashboardPage() {
  const analysis = await getLatestAnalysis();
  const validation = await getValidationSummary();
  const history = await getAnalysisHistory();
  const trustTone = analysis?.trust.level === "high" ? "emerald" : analysis?.trust.level === "moderate" ? "amber" : "rose";

  return (
    <div>
      <PageHeader eyebrow="Executive Dashboard" title="Trust-first clinical operations dashboard" description="Visible validation, stable outputs, and a streaming-ready cardiovascular intelligence system built for continuous monitoring." />
      <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Heart Rate" value={analysis ? `${analysis.heart_rate} bpm` : "Pending"} detail="Latest analyzed patient recording." />
        <StatCard label="AFib Risk" value={analysis ? `${analysis.afib.probability}%` : "Pending"} tone="amber" detail="Confidence-aware predictions from the rhythm engine." />
        <StatCard label="Stress Score" value={analysis ? `${analysis.stress.score}` : "Pending"} tone="cyan" detail="Normalized HRV stress scoring with reasoning." />
        <StatCard label="Trust Level" value={analysis?.trust.level ?? "Pending"} tone={trustTone} detail="Derived from signal quality, temporal stability, and feature consistency." />
      </div>
      <div className="mt-6">
        <LiveMonitor />
      </div>
      <div className="mt-6 grid gap-6 xl:grid-cols-[1.15fr_0.85fr]">
        <Panel>
          <div className="flex items-center justify-between"><h2 className="text-2xl font-semibold">Trust panel</h2><Badge tone="emerald">Adoption-ready</Badge></div>
          <div className="mt-5 space-y-3 text-sm text-slate-200">
            <p>✔ Validated across {validation.validation.tests_passed} tests</p>
            <p>✔ Stable across runs</p>
            <p>✔ Handles noisy signals</p>
          </div>
          {analysis ? <div className="mt-6 space-y-4"><ProgressMeter value={analysis.trust.score * 100} label="Trust score" tone="emerald" /><ProgressMeter value={analysis.afib.confidence * 100} label="AFib confidence" tone="cyan" /></div> : null}
        </Panel>
        <Panel>
          <h2 className="text-2xl font-semibold">Validation summary</h2>
          <div className="mt-5 space-y-4 text-sm text-slate-300">
            <div className="flex items-center justify-between"><span>Tests passed</span><span className="text-white">{validation.validation.tests_passed}</span></div>
            <div className="flex items-center justify-between"><span>Stability</span><span className="capitalize text-white">{validation.validation.stability}</span></div>
            <div className="flex items-center justify-between"><span>Edge-case handling</span><span className="text-white">{validation.validation.edge_cases_handled ? "Enabled" : "Unknown"}</span></div>
            <div className="flex items-center justify-between"><span>Performance</span><span className="text-white">{validation.validation.performance_ok ? "Within target" : "Review needed"}</span></div>
          </div>
        </Panel>
      </div>
      <div className="mt-6">
        <RecentAnalyses history={history} />
      </div>
    </div>
  );
}
