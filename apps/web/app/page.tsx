import Link from "next/link";
import { Badge } from "@/components/badge";
import { PageHeader } from "@/components/page-header";
import { Panel } from "@/components/panel";
import { getLatestAnalysis, getValidationSummary } from "@/lib/server-data";

export default async function HomePage() {
  const validation = await getValidationSummary();
  const analysis = await getLatestAnalysis();

  return (
    <div>
      <PageHeader eyebrow="VitalsOS / Trust-first platform" title="Adoption-ready ECG intelligence for real clinical review." description="Confidence-aware predictions, segment-level rhythm analysis, and visible validation built into the product surface from the first screen." />
      <div className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
        <Panel className="p-8">
          <div className="flex flex-wrap items-center gap-3">
            <Badge tone="emerald">Explainable rhythm intelligence</Badge>
            <Badge tone="cyan">Segment-level rhythm analysis</Badge>
            <Badge tone="amber">Confidence-aware predictions</Badge>
          </div>
          <h2 className="mt-6 max-w-3xl font-[family-name:var(--font-display)] text-4xl leading-tight md:text-6xl">Validated across synthetic and noisy conditions.</h2>
          <p className="mt-5 max-w-2xl text-base leading-8 text-slate-300">The demo flow is simple: upload ECG, inspect waveform instantly, and review AFib reasoning, stress state, trust level, and validation evidence in one place.</p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/ecg" className="rounded-full border border-cyan-400/20 bg-cyan-500/10 px-5 py-3 text-sm text-cyan-200">Start ECG analysis</Link>
            <Link href="/dashboard" className="rounded-full border border-white/10 bg-white/[0.05] px-5 py-3 text-sm text-slate-200">Open executive dashboard</Link>
          </div>
        </Panel>
        <Panel className="p-8">
          <p className="font-mono text-xs uppercase tracking-[0.35em] text-emerald-300">Trust snapshot</p>
          <div className="mt-6 space-y-5 text-sm text-slate-300">
            <div className="flex items-center justify-between"><span>Validated tests</span><span className="text-xl font-semibold text-white">{validation.validation.tests_passed}</span></div>
            <div className="flex items-center justify-between"><span>Stability</span><span className="capitalize text-xl font-semibold text-white">{validation.validation.stability}</span></div>
            <div className="flex items-center justify-between"><span>Latest trust level</span><span className="capitalize text-xl font-semibold text-white">{analysis?.trust.level ?? "pending"}</span></div>
          </div>
        </Panel>
      </div>
    </div>
  );
}
