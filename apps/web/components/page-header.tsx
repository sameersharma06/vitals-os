export function PageHeader({ eyebrow, title, description }: { eyebrow: string; title: string; description: string }) {
  return (
    <div className="mb-8">
      <p className="font-mono text-xs uppercase tracking-[0.35em] text-cyan-300/80">{eyebrow}</p>
      <h1 className="mt-3 font-[family-name:var(--font-display)] text-4xl md:text-5xl">{title}</h1>
      <p className="mt-3 max-w-3xl text-sm leading-7 text-slate-400 md:text-base">{description}</p>
    </div>
  );
}
