import { PageHeader } from "@/components/page-header";
import { Panel } from "@/components/panel";

const layers = [
  "Wearable ECG binary capture",
  "Next.js trust-first dashboard",
  "Go gateway surface",
  "Python intelligence pipeline",
  "Validation + persistence layer",
];

export default function ArchitecturePage() {
  return (
    <div>
      <PageHeader eyebrow="Architecture" title="Hybrid Go + Python intelligence architecture" description="A trust-first architecture page for the demo narrative, showing how the product surface, validation layer, and intelligence core fit together." />
      <div className="grid gap-6 xl:grid-cols-[1fr_1fr]">
        <Panel>
          <pre className="overflow-auto rounded-[24px] border border-white/10 bg-[#081019] p-5 font-mono text-sm leading-7 text-slate-200">{`Wearable Device Layer
  -> ECG Binary Records
  -> Go Gateway
  -> Python Intelligence Core
  -> Validation Runner
  -> Trust-first Next.js UI`}</pre>
        </Panel>
        <Panel>
          <ul className="space-y-3 text-sm text-slate-300">{layers.map((layer) => <li key={layer}>• {layer}</li>)}</ul>
        </Panel>
      </div>
    </div>
  );
}
