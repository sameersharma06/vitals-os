import { readFile } from "node:fs/promises";
import path from "node:path";
import { NextResponse } from "next/server";

export async function GET() {
  try {
    const file = await readFile(path.join(process.cwd(), "..", "services", "intelligence", "analysis_history.json"), "utf8");
    const payload = JSON.parse(file) as { history?: unknown[] };
    return NextResponse.json({ history: Array.isArray(payload.history) ? payload.history : [] });
  } catch {
    return NextResponse.json({ history: [] });
  }
}
