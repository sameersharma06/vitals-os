import { Badge } from "@/components/badge";
import { PageHeader } from "@/components/page-header";
import { Panel } from "@/components/panel";
import { ProgressMeter } from "@/components/progress-meter";
import { SegmentTimeline } from "@/components/timeline";
import { getLatestAnalysis } from "@/lib/server-data";

export default async function RhythmPage() {
  const analysis = await getLatestAnalysis();
  return (
    <div>
      <PageHeader eyebrow="Rhythm Intelligence" title="Explainable rhythm intelligence" description="Review AFib probability, confidence meter, reasoning, and segment-level rhythm analysis in a single clinical narrative." />
      <div className="grid gap-6 xl:grid-cols-[0.9fr_1.1fr]">
        <Panel>
          <div className="flex items-center justify-between"><h2 className="text-2xl font-semibold">Rhythm confidence</h2>{analysis ? <Badge tone={analysis.afib.label === "afib" ? "rose" : analysis.afib.label === "possible-afib" ? "amber" : "emerald"}>{analysis.afib.label}</Badge> : null}</div>
          {analysis ? <div className="mt-6 space-y-5"><ProgressMeter value={analysis.afib.probability} label="AFib probability" tone="amber" /><ProgressMeter value={analysis.afib.confidence * 100} label="Confidence meter" tone="cyan" /><ul className="space-y-2 text-sm text-slate-300">{analysis.afib.reasoning.map((reason) => <li key={reason}>• {reason}</li>)}</ul></div> : <p className="mt-4 text-sm text-slate-400">Run an ECG upload to populate rhythm review.</p>}
        </Panel>
        <Panel>
          <h2 className="text-2xl font-semibold">Segment-level rhythm analysis</h2>
          <div className="mt-6">{analysis ? <SegmentTimeline segments={analysis.segments} /> : <p className="text-sm text-slate-400">Segments appear after analysis.</p>}</div>
        </Panel>
      </div>
    </div>
  );
}
