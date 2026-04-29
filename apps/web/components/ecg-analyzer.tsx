"use client";

import { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { Badge } from "@/components/badge";
import { Panel } from "@/components/panel";
import { ProgressMeter } from "@/components/progress-meter";

type Analysis = {
  heart_rate: number;
  rr_intervals: number[];
  r_peaks: number[];
  signal_quality: { status: string; confidence: number };
  afib: { probability: number; confidence: number; label: string; reasoning: string[] };
  segments: { start: number; end: number; rhythm: string; probability?: number }[];
  stress: { score: number; state: string; reasoning: string[] };
  risk: { score: number; level: string };
  trust: { level: string; score: number; based_on: string[] };
  validation_summary: { tests_passed: number; stability: string; edge_cases_handled: boolean };
};

function parseBinary(buffer: ArrayBuffer) {
  const view = new DataView(buffer);
  const values: number[] = [];
  const timestamps: number[] = [];
  for (let offset = 0; offset + 10 <= view.byteLength; offset += 10) {
    values.push(view.getInt16(offset, true));
    timestamps.push(Number(view.getBigInt64(offset + 2, true)));
  }
  return { values, timestamps };
}

function waveformPoints(values: number[]) {
  if (!values.length) return "";
  const step = Math.max(1, Math.floor(values.length / 220));
  const sampled = values.filter((_, index) => index % step === 0);
  const min = Math.min(...sampled);
  const max = Math.max(...sampled);
  return sampled.map((value, index) => {
    const x = (index / Math.max(sampled.length - 1, 1)) * 1000;
    const normalized = max === min ? 0.5 : (value - min) / (max - min);
    const y = 220 - normalized * 180;
    return `${x},${y}`;
  }).join(" ");
}

export function ECGAnalyzer() {
  const router = useRouter();
  const [fileName, setFileName] = useState<string>("No file selected");
  const [signal, setSignal] = useState<number[]>([]);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const points = useMemo(() => waveformPoints(signal), [signal]);

  async function onFileChange(file: File | null) {
    if (!file) return;
    setFileName(file.name);
    setError(null);
    const buffer = await file.arrayBuffer();
    const parsed = parseBinary(buffer);
    setSignal(parsed.values);
    const body = new FormData();
    body.append("file", new Blob([buffer]), file.name);
    setLoading(true);
    try {
      const response = await fetch("/api/analyze", { method: "POST", body });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail ?? "Analysis failed");
      setAnalysis(payload.analysis as Analysis);
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid gap-6 xl:grid-cols-[1.6fr_0.9fr]">
      <Panel className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-sm text-slate-400">Upload ECG file</p>
            <h2 className="mt-1 text-2xl font-semibold">Explainable rhythm intelligence</h2>
          </div>
          <label className="inline-flex cursor-pointer rounded-full border border-cyan-400/20 bg-cyan-500/10 px-4 py-2 text-sm text-cyan-200 transition hover:bg-cyan-500/15">
            Select ECG
            <input className="hidden" type="file" accept=".bin" onChange={(event) => onFileChange(event.target.files?.[0] ?? null)} />
          </label>
        </div>
        <p className="mt-4 text-sm text-slate-400">{loading ? "Analyzing signal..." : fileName}</p>
        <div className="mt-6 rounded-[24px] border border-white/10 bg-[#081019] p-4">
          <svg viewBox="0 0 1000 240" className="h-[280px] w-full">
            <polyline fill="none" stroke="rgba(34,211,238,0.9)" strokeWidth="2" points={points || "0,120 1000,120"} />
            {analysis?.r_peaks.map((peak, index) => {
              const x = signal.length ? (peak / signal.length) * 1000 : 0;
              return <circle key={`${peak}-${index}`} cx={x} cy={40} r={4} fill="rgba(251,113,133,0.9)" />;
            })}
          </svg>
        </div>
        {error ? <p className="mt-4 text-sm text-rose-300">{error}</p> : null}
      </Panel>
      <div className="space-y-6">
        <Panel>
          <div className="flex items-center justify-between"><span className="text-sm text-slate-400">Instant analysis</span>{analysis ? <Badge tone={analysis.trust.level === "high" ? "emerald" : analysis.trust.level === "moderate" ? "amber" : "rose"}>{analysis.trust.level} trust</Badge> : null}</div>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <div><p className="text-sm text-slate-400">BPM</p><p className="mt-2 text-3xl font-semibold text-cyan-300">{analysis?.heart_rate ?? "--"}</p></div>
            <div><p className="text-sm text-slate-400">AFib risk</p><p className="mt-2 text-3xl font-semibold text-amber-300">{analysis ? `${analysis.afib.probability}%` : "--"}</p></div>
          </div>
          {analysis ? <div className="mt-5 space-y-4"><ProgressMeter value={analysis.afib.confidence * 100} label="Confidence meter" tone="cyan" /><ProgressMeter value={analysis.signal_quality.confidence * 100} label="Signal quality" tone="emerald" /></div> : null}
        </Panel>
        <Panel>
          <p className="text-sm text-slate-400">Reasoning</p>
          <ul className="mt-4 space-y-2 text-sm text-slate-200">
            {(analysis?.afib.reasoning ?? ["Segment-level rhythm analysis appears after upload."]).map((reason) => <li key={reason}>• {reason}</li>)}
          </ul>
        </Panel>
      </div>
    </div>
  );
}
