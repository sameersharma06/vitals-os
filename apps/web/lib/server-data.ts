import { readFile } from "node:fs/promises";
import path from "node:path";

function resolveIntelligenceDir() {
  const cwd = process.cwd();
  const direct = path.join(cwd, "..", "services", "intelligence");
  const nested = path.join(cwd, "apps", "web", "..", "..", "services", "intelligence");
  const currentApp = path.join(cwd, "..", "..", "services", "intelligence");
  return [direct, currentApp, nested][0] ?? direct;
}

const intelligenceDir = resolveIntelligenceDir();

export type ValidationSummary = {
  validation: {
    tests_passed: number;
    stability: string;
    edge_cases_handled: boolean;
    total_tests?: number;
    passed?: number;
    failed?: number;
    performance_ok?: boolean;
  };
  results?: Array<{ name: string; passed: boolean; outputs: Record<string, unknown> }>;
};

export type AnalysisHistoryItem = {
  timestamp: string;
  heart_rate: number;
  afib_probability: number;
  afib_label: string;
  stress_score: number;
  stress_state: string;
  trust_level: string;
};

export type AnalysisResult = {
  heart_rate: number;
  afib: { probability: number; confidence: number; label: string; reasoning: string[] };
  signal_quality: { status: string; confidence: number };
  stress: { score: number; state: string; reasoning: string[] };
  risk: { score: number; level: string };
  trust: { level: string; score: number; based_on: string[] };
  validation_summary: { tests_passed: number; stability: string; edge_cases_handled: boolean };
  segments: Array<{ start: number; end: number; rhythm: string; probability?: number }>;
  rr_intervals: number[];
  r_peaks: number[];
};

async function readFromCandidates(relativePath: string) {
  const candidates = [
    path.join(process.cwd(), "..", "services", "intelligence", relativePath),
    path.join(process.cwd(), "..", "..", "services", "intelligence", relativePath),
    path.join(process.cwd(), "services", "intelligence", relativePath),
    path.join(intelligenceDir, relativePath),
  ];

  for (const candidate of candidates) {
    try {
      return await readFile(candidate, "utf8");
    } catch {
      continue;
    }
  }
  throw new Error(`Unable to read ${relativePath}`);
}

function fallbackValidation(): ValidationSummary {
  return { validation: { tests_passed: 0, stability: "medium", edge_cases_handled: false } };
}

export async function getValidationSummary(): Promise<ValidationSummary> {
  try {
    const payload = JSON.parse(await readFromCandidates(path.join("test_suite", "latest_validation_summary.json"))) as ValidationSummary;
    const validation = payload.validation ?? {};
    payload.validation = {
      tests_passed: Number(validation.tests_passed ?? validation.passed ?? 0),
      stability: String(validation.stability ?? "medium"),
      edge_cases_handled: Boolean(validation.edge_cases_handled ?? false),
      total_tests: Number(validation.total_tests ?? 0),
      passed: Number(validation.passed ?? validation.tests_passed ?? 0),
      failed: Number(validation.failed ?? 0),
      performance_ok: Boolean(validation.performance_ok ?? false),
    };
    return payload;
  } catch {
    return fallbackValidation();
  }
}

export async function getLatestAnalysis(): Promise<AnalysisResult | null> {
  try {
    return JSON.parse(await readFromCandidates("latest_analysis.json")) as AnalysisResult;
  } catch {
    return null;
  }
}

export async function getAnalysisHistory(): Promise<AnalysisHistoryItem[]> {
  try {
    const payload = JSON.parse(await readFromCandidates("analysis_history.json")) as { history?: AnalysisHistoryItem[] };
    return Array.isArray(payload.history) ? [...payload.history].reverse() : [];
  } catch {
    return [];
  }
}
