"use client";

import { useEffect, useMemo, useState, useRef } from "react";
import { Badge } from "@/components/badge";
import { Panel } from "@/components/panel";
import { ProgressMeter } from "@/components/progress-meter";

type ClinicalMetrics = {
  rr_metrics?: { sdnn?: number; rmssd?: number; cv?: number };
  entropy?: { normalized?: number };
  rr_integrity?: { valid_pct?: number };
  feature_agreement?: { score?: number };
  system_confidence?: { score?: number };
};

type LiveData = {
  heart_rate: number;
  afib: { probability: number; confidence: number; label: string; reasoning: string[] };
  stress: { score: number; state: string; reasoning: string[] };
  signal_quality: { status: string; confidence: number };
  trust: { level: string; score: number };
  risk: { score: number; level: string };
  stream?: { device_id: string; samples_in_buffer: number };
  clinical?: ClinicalMetrics;
};

type StatusPayload = { status: "no-stream" | "unavailable" | "waiting" };
type LatestPayload = LiveData | StatusPayload;

type AlertItem = {
  id: string;
  type: string;
  severity: "low" | "moderate" | "high";
  timestamp: string;
  reasoning: string[];
};

const VALID_STATUS = ["no-stream", "unavailable", "waiting"] as const;

// ------------------ TYPE GUARDS ------------------
function isLiveData(data: any): data is LiveData {
  return (
    data &&
    typeof data === "object" &&
    typeof data.heart_rate === "number" &&
    data.afib &&
    typeof data.afib.probability === "number" &&
    data.stress &&
    typeof data.stress.score === "number"
  );
}

function isStatusPayload(data: any): data is StatusPayload {
  return data && VALID_STATUS.includes(data.status);
}

// ------------------ FORMATTERS ------------------
const formatPercent = (v: number) => `${(v * 100).toFixed(1)}%`;
const formatScore = (v: number) => Math.round(v);
const formatBpm = (v: number) => `${Math.round(v)} bpm`;

function relativeTime(timestamp: string) {
  const diffMs = Date.now() - new Date(timestamp).getTime();
  const diffMinutes = Math.max(0, Math.floor(diffMs / 60000));
  if (diffMinutes < 1) return "Just now";
  if (diffMinutes < 60) return `${diffMinutes} min ago`;
  const diffHours = Math.floor(diffMinutes / 60);
  if (diffHours < 24) return `${diffHours} hr ago`;
  return `${Math.floor(diffHours / 24)} day ago`;
}

export function LiveMonitor() {
  const [latest, setLatest] = useState<LatestPayload>({ status: "no-stream" });
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [loading, setLoading] = useState(true);

  const retryCount = useRef(0);
  const lastUpdateRef = useRef(Date.now());
  const alertKeys = useRef(new Set<string>());

  const hasStream = isLiveData(latest);
  const isConnected = !loading;
  const isStale = Date.now() - lastUpdateRef.current > 5000;

  const statusCopy = useMemo(() => {
    if (!isConnected) return "Connecting...";
    if (!hasStream) return "Awaiting stream";
    if (isStale) return "Stream delayed";
    return "Live monitoring active";
  }, [hasStream, isConnected, isStale]);

  // ------------------ WEBSOCKET ------------------
  useEffect(() => {
    let mounted = true;
    let ws: WebSocket | null = null;
    let reconnectTimeout: number;

    const connect = () => {
      if (!mounted) return;

      const wsUrl =
        process.env.NEXT_PUBLIC_WS_URL ||
        "ws://127.0.0.1:8000/ws/stream";

      ws = new WebSocket(wsUrl);

      ws.onopen = () => {
        retryCount.current = 0;
        if (mounted) setLoading(false);
      };

      ws.onmessage = (event) => {
        if (!mounted) return;

        try {
          const data = JSON.parse(event.data);

          if (isLiveData(data)) {
            lastUpdateRef.current = Date.now();
            setLatest({ ...data });
          } else if (isStatusPayload(data)) {
            setLatest({ status: data.status });
          }

        } catch (err) {
          console.error("WS parse error:", err);
        }
      };

      ws.onclose = () => {
        if (mounted) {
          const delay = Math.min(1000 * 2 ** retryCount.current, 10000);
          retryCount.current++;
          reconnectTimeout = window.setTimeout(connect, delay);
        }
      };
    };

    connect();

    return () => {
      mounted = false;
      if (ws) ws.close();
      window.clearTimeout(reconnectTimeout);
    };
  }, []);

  // ------------------ ALERT SYSTEM ------------------
  useEffect(() => {
    if (!hasStream) return;

    const newAlerts: AlertItem[] = [];
    const now = new Date().toISOString();

    const push = (type: string, severity: AlertItem["severity"], reasoning: string[]) => {
      const key = `${type}-${severity}`;
      if (alertKeys.current.has(key)) return;
      alertKeys.current.add(key);

      newAlerts.push({
        id: `${type}-${severity}-${Date.now()}-${Math.random()}`, // ✅ FIXED
        type,
        severity,
        timestamp: now,
        reasoning,
      });
    };

    // 🔴 HIGH
    if (latest.afib.probability > 0.7) {
      push("afib", "high", latest.afib.reasoning);
    }

    // 🟡 MODERATE
    if (latest.afib.probability > 0.2) {
      push("afib", "moderate", ["Elevated AFib probability"]);
    }

    if (latest.stress.score > 50) {
      push("stress", "moderate", latest.stress.reasoning);
    }

    // 🟢 LOW
    if (latest.signal_quality.confidence < 0.5) {
      push("signal", "low", ["Low signal quality"]);
    }

    // ⚠️ SYSTEM
    if (isStale) {
      push("system", "moderate", ["No recent data"]);
    }

    if (newAlerts.length) {
      setAlerts((prev) =>
        [...newAlerts, ...prev]
          .sort((a, b) =>
            a.severity === "high" ? -1 :
              b.severity === "high" ? 1 :
                a.severity === "moderate" ? -1 : 1
          )
          .slice(0, 8)
      );
    }
  }, [latest, hasStream, isStale]);

  const afib = hasStream ? latest.afib : null;
  const stress = hasStream ? latest.stress : null;
  const clinical = hasStream ? latest.clinical : null;

  return (
    <div className="grid gap-6 xl:grid-cols-[1fr_0.9fr]">
      {/* MAIN PANEL */}
      <Panel>
        <div className="flex justify-between">
          <div>
            <h2 className="text-xl">Demo Patient</h2>
            <p className="text-sm text-slate-400">{statusCopy}</p>
          </div>
        </div>

        {hasStream && (
          <>
            <div className="mt-6 grid md:grid-cols-3 gap-4">
              <div>
                <p>Heart rate</p>
                <p>{formatBpm(latest.heart_rate)}</p>
              </div>

              <div>
                <p>AFib</p>
                <p>{formatPercent(afib?.probability || 0)}</p>
              </div>

              <div>
                <p>Stress</p>
                <p>{formatScore(stress?.score || 0)}</p>
              </div>
            </div>

            {clinical && (
              <div className="mt-6 grid md:grid-cols-2 gap-4 border-t pt-4">
                <div>SDNN: {clinical.rr_metrics?.sdnn?.toFixed(3) ?? "--"}</div>
                <div>RMSSD: {clinical.rr_metrics?.rmssd?.toFixed(3) ?? "--"}</div>
                <div>Entropy: {clinical.entropy?.normalized?.toFixed(2) ?? "--"}</div>
                <div>Confidence: {clinical.system_confidence?.score?.toFixed(2) ?? "--"}</div>
              </div>
            )}

            <div className="mt-6 grid md:grid-cols-2 gap-4">
              <ProgressMeter value={(afib?.confidence || 0) * 100} label="AFib confidence" tone="cyan" />
              <ProgressMeter value={(latest.signal_quality?.confidence || 0) * 100} label="Signal quality" tone="emerald" />
            </div>
          </>
        )}
      </Panel>

      {/* ALERT PANEL */}
      <Panel>
        <div className="flex justify-between">
          <h2 className="text-xl">Alert Queue</h2>
          <Badge tone="slate">{alerts.length}</Badge>
        </div>

        {alerts.length === 0 ? (
          <p className="mt-4 text-sm text-slate-400">No alerts</p>
        ) : (
          <div className="mt-4 space-y-3">
            {alerts.map((a) => (
              <div key={a.id} className="p-4 border rounded-xl">
                <div className="flex justify-between">
                  <span>{a.type.toUpperCase()}</span>
                  <Badge tone={a.severity === "high" ? "rose" : "amber"}>
                    {a.severity}
                  </Badge>
                </div>
                <p className="text-xs text-slate-400">{relativeTime(a.timestamp)}</p>
                <ul className="mt-2 text-sm">
                  {a.reasoning.map((r) => (
                    <li key={r}>• {r}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        )}
      </Panel>
    </div>
  );
}