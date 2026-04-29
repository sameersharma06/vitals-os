export function Topbar() {
  return (
    <header className="flex items-center justify-between gap-4 border-b border-white/10 px-5 py-4 md:px-8">
      <div>
        <p className="font-mono text-xs uppercase tracking-[0.35em] text-cyan-300/80">Confidence-aware predictions</p>
        <h2 className="mt-2 font-[family-name:var(--font-display)] text-2xl">Trust-first clinical intelligence</h2>
      </div>
      <div className="rounded-full border border-white/10 bg-white/[0.04] px-4 py-2 text-sm text-slate-300">
        Validated across synthetic and noisy conditions
      </div>
    </header>
  );
}
