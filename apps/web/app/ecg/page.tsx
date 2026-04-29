import { ECGAnalyzer } from "@/components/ecg-analyzer";
import { PageHeader } from "@/components/page-header";

export default function ECGPage() {
  return (
    <div>
      <PageHeader eyebrow="ECG Analyzer" title="Upload, inspect, and explain every signal." description="Upload ECG, show waveform instantly, then surface AFib reasoning, segments, stress, trust, and validation without breaking flow." />
      <ECGAnalyzer />
    </div>
  );
}
