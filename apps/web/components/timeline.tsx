import { Badge } from "@/components/badge";

type Segment = { start: number; end: number; rhythm: string; probability?: number };

export function SegmentTimeline({ segments }: { segments: Segment[] }) {
  return (
    <div className="space-y-3">
      {segments.map((segment, index) => {
        const tone = segment.rhythm === "afib" ? "rose" : segment.rhythm === "possible-afib" || segment.rhythm === "irregular" ? "amber" : "emerald";
        return (
          <div key={`${segment.start}-${index}`} className="rounded-2xl border border-white/10 bg-black/20 p-4">
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="text-sm text-slate-400">{segment.start.toFixed(1)}s - {segment.end.toFixed(1)}s</p>
                <p className="mt-1 text-base font-medium text-white">{segment.rhythm}</p>
              </div>
              <Badge tone={tone}>{segment.probability ? `${segment.probability.toFixed(0)}%` : segment.rhythm}</Badge>
            </div>
          </div>
        );
      })}
    </div>
  );
}
