import Link from "next/link";

const links = [
  { href: "/", label: "Overview" },
  { href: "/dashboard", label: "Dashboard" },
  { href: "/ecg", label: "ECG Analyzer" },
  { href: "/rhythm", label: "Rhythm" },
  { href: "/stress", label: "Stress" },
  { href: "/architecture", label: "Architecture" },
];

export function Sidebar() {
  return (
    <aside className="hidden w-72 shrink-0 rounded-[32px] border border-white/10 bg-black/30 p-6 backdrop-blur-xl lg:block">
      <div className="mb-8">
        <p className="font-mono text-xs uppercase tracking-[0.35em] text-cyan-300/80">VitalsOS</p>
        <h1 className="mt-3 font-[family-name:var(--font-display)] text-3xl">Adoption-ready intelligence</h1>
        <p className="mt-3 text-sm leading-6 text-slate-400">Explainable rhythm intelligence, confidence-aware predictions, and segment-level rhythm analysis.</p>
      </div>
      <nav className="space-y-2">
        {links.map((link) => (
          <Link key={link.href} href={link.href} className="block rounded-2xl border border-transparent px-4 py-3 text-sm text-slate-300 transition hover:border-cyan-400/20 hover:bg-white/[0.04] hover:text-white">
            {link.label}
          </Link>
        ))}
      </nav>
      <div className="mt-8 rounded-3xl border border-emerald-400/20 bg-emerald-500/5 p-4">
        <p className="font-mono text-xs uppercase tracking-[0.3em] text-emerald-300">Trust Layer</p>
        <p className="mt-3 text-sm leading-6 text-slate-300">Validated across synthetic and noisy conditions.</p>
      </div>
    </aside>
  );
}
