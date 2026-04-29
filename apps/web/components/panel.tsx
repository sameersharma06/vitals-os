export function Panel({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <div className={`rounded-[28px] border border-white/10 bg-white/[0.04] p-5 shadow-[0_0_60px_rgba(15,23,42,0.18)] ${className}`}>{children}</div>;
}
