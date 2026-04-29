import { NextResponse } from "next/server";

export async function POST(request: Request) {
  const formData = await request.formData();
  try {
    const response = await fetch("http://127.0.0.1:8000/analyze", { method: "POST", body: formData, cache: "no-store" });
    const payload = await response.json();
    return NextResponse.json(payload, { status: response.status });
  } catch {
    return NextResponse.json({ detail: "VitalsOS intelligence API is unavailable. Start python3 services/intelligence/api.py and retry." }, { status: 503 });
  }
}
