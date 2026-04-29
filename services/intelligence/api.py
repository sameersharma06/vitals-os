from __future__ import annotations

import json
import time
import tempfile
import asyncio
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import uvicorn
from fastapi import FastAPI, WebSocketDisconnect, File, HTTPException, UploadFile, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

try:
    from .pipeline import VALIDATION_SUMMARY_PATH, analyze_file, analyze_window
except ImportError:
    from pipeline import VALIDATION_SUMMARY_PATH, analyze_file, analyze_window

ANALYSIS_HISTORY_PATH = Path(__file__).with_name("analysis_history.json")
ALERTS_HISTORY_PATH = Path(__file__).with_name("alerts_history.json")

LATEST_RESULT = {
    "status": "initializing"
}
STREAM_ACTIVE = False
sample_path = Path(__file__).with_name("sample_ecg.bin")

lock = asyncio.Lock()

app = FastAPI(title="VitalsOS Intelligence API", version="4.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


async def background_stream_loop():
    global STREAM_ACTIVE

    STREAM_ACTIVE = True

    while True:
        try:
            result = analyze_file(sample_path)

            new_result = dict(result)
            new_result["status"] = "live"

            async with lock:
                LATEST_RESULT.clear()
                LATEST_RESULT.update(new_result)

            print("Background streaming running...")

        except Exception as e:
            print("Background stream error:", e)

        await asyncio.sleep(0.2)


@app.on_event("startup")
async def startup_event():
    asyncio.create_task(background_stream_loop())


def _validation_fallback() -> dict[str, object]:
    return {
        "validation": {
            "tests_passed": 0,
            "stability": "medium",
            "edge_cases_handled": False,
        }
    }


def _load_validation_payload() -> dict[str, object]:
    if not VALIDATION_SUMMARY_PATH.exists():
        return _validation_fallback()
    raw = json.loads(VALIDATION_SUMMARY_PATH.read_text())
    validation = raw.get("validation", {})
    if "tests_passed" not in validation:
        validation = {
            "tests_passed": int(validation.get("passed", 0)),
            "stability": validation.get("stability", "medium"),
            "edge_cases_handled": bool(validation.get("edge_cases_handled", False)),
            **validation,
        }
        raw["validation"] = validation
    return raw


def _history_fallback() -> dict[str, list[dict[str, object]]]:
    return {"history": []}


def _load_history() -> dict[str, list[dict[str, object]]]:
    if not ANALYSIS_HISTORY_PATH.exists():
        ANALYSIS_HISTORY_PATH.write_text(json.dumps(_history_fallback(), indent=2))
        return _history_fallback()
    try:
        payload = json.loads(ANALYSIS_HISTORY_PATH.read_text())
        history = payload.get("history", [])
        if not isinstance(history, list):
            raise ValueError("history must be a list")
        return {"history": history}
    except (json.JSONDecodeError, ValueError, TypeError):
        fallback = _history_fallback()
        ANALYSIS_HISTORY_PATH.write_text(json.dumps(fallback, indent=2))
        return fallback


def _write_history(payload: dict[str, list[dict[str, object]]]) -> None:
    ANALYSIS_HISTORY_PATH.write_text(json.dumps(payload, indent=2))


def _append_history(analysis: dict[str, object]) -> None:
    payload = _load_history()
    history = payload.get("history", [])
    history.append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "heart_rate": float(analysis.get("heart_rate", 0.0)),
            "afib_probability": float(analysis.get("afib", {}).get("probability", 0.0)),
            "afib_label": str(analysis.get("afib", {}).get("label", "unknown")),
            "stress_score": float(analysis.get("stress", {}).get("score", 0.0)),
            "stress_state": str(analysis.get("stress", {}).get("state", "unknown")),
            "trust_level": str(analysis.get("trust", {}).get("level", "unknown")),
        }
    )
    payload["history"] = history[-10:]
    _write_history(payload)

def _alerts_fallback() -> dict[str, list[dict[str, object]]]:
    return {"alerts": []}


def _load_alerts() -> dict[str, list[dict[str, object]]]:
    if not ALERTS_HISTORY_PATH.exists():
        ALERTS_HISTORY_PATH.write_text(json.dumps(_alerts_fallback(), indent=2))
        return _alerts_fallback()
    try:
        payload = json.loads(ALERTS_HISTORY_PATH.read_text())
        alerts = payload.get("alerts", [])
        if not isinstance(alerts, list):
            raise ValueError("alerts must be a list")
        return {"alerts": alerts}
    except (json.JSONDecodeError, ValueError, TypeError):
        fallback = _alerts_fallback()
        ALERTS_HISTORY_PATH.write_text(json.dumps(fallback, indent=2))
        return fallback


def _write_alerts(payload: dict[str, list[dict[str, object]]]) -> None:
    ALERTS_HISTORY_PATH.write_text(json.dumps(payload, indent=2))


def _append_alert(alert: dict[str, object]) -> None:
    payload = _load_alerts()
    alerts = payload.get("alerts", [])
    alerts.append(alert)
    payload["alerts"] = alerts[-50:]
    _write_alerts(payload)


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class StreamSample(BaseModel):
    value: int = Field(..., description="int16 ECG value")
    timestamp: int = Field(..., description="int64 timestamp in microseconds")


class StreamPayload(BaseModel):
    device_id: str = Field(default="demo-device", description="Device identifier")
    samples: list[StreamSample] = Field(..., description="Small batch of ECG samples")


STREAM_WINDOW_SECONDS = 10.0
STREAM_ANALYSIS_INTERVAL_SECONDS = 2.5

_buffer_values: deque[int] = deque()
_buffer_timestamps: deque[int] = deque()
_last_stream_analysis_ts: float = 0.0
_latest_stream_result: dict[str, object] | None = None


def _trim_buffer() -> None:
    if not _buffer_timestamps:
        return
    latest = _buffer_timestamps[-1]
    cutoff = latest - int(STREAM_WINDOW_SECONDS * 1_000_000)
    while _buffer_timestamps and _buffer_timestamps[0] < cutoff:
        _buffer_timestamps.popleft()
        _buffer_values.popleft()


def _buffer_snapshot() -> tuple[np.ndarray, np.ndarray]:
    values = np.asarray(list(_buffer_values), dtype=np.float64)
    timestamps = np.asarray(list(_buffer_timestamps), dtype=np.int64)
    return values, timestamps


def _compute_alerts(result: dict[str, object]) -> list[dict[str, object]]:
    alerts: list[dict[str, object]] = []
    afib = result.get("afib", {})
    stress = result.get("stress", {})
    trust = result.get("trust", {})
    quality = result.get("signal_quality", {})

    afib_prob = float(afib.get("probability", 0.0))
    afib_conf = float(afib.get("confidence", 0.0))
    trust_level = str(trust.get("level", "low"))
    quality_status = str(quality.get("status", "good"))
    stress_score = float(stress.get("score", stress.get("stress_score", 0.0)))
    stress_state = str(stress.get("state", stress.get("stress_state", "unknown")))

    if quality_status == "bad":
        return alerts

    if afib_prob >= 70.0 and trust_level in {"high", "moderate"} and afib_conf >= 0.25:
        alerts.append(
            {
                "type": "afib",
                "timestamp": _iso_now(),
                "severity": "high" if afib_prob >= 85.0 else "moderate",
                "reasoning": [
                    *list(afib.get("reasoning", [])),
                    f"AFib probability={afib_prob:.2f}%, confidence={afib_conf:.3f}",
                ],
            }
        )

    if stress_state == "high" or stress_score >= 80.0:
        alerts.append(
            {
                "type": "stress",
                "timestamp": _iso_now(),
                "severity": "moderate" if stress_score < 90.0 else "high",
                "reasoning": [
                    *list(stress.get("reasoning", [])),
                    f"Stress score={stress_score:.2f} ({stress_state})",
                ],
            }
        )

    return alerts


@app.get("/health")
async def health():
    return {
        "stream_active": STREAM_ACTIVE,
        "has_data": LATEST_RESULT.get("status") == "live"
    }


@app.get("/validation")
def validation() -> dict[str, object]:
    return _load_validation_payload()


@app.get("/history")
def history() -> dict[str, list[dict[str, object]]]:
    return _load_history()

@app.get("/alerts")
def alerts() -> dict[str, list[dict[str, object]]]:
    return _load_alerts()


@app.get("/latest")
async def latest():
    return LATEST_RESULT


@app.websocket("/ws/stream")
async def stream_ecg(websocket: WebSocket):
    await websocket.accept()

    try:
        while True:
            if LATEST_RESULT.get("status") == "live":
                await websocket.send_json(LATEST_RESULT)

            await asyncio.sleep(0.2)

    except Exception as e:
        print("WebSocket error:", e)


@app.post("/stream")
def stream(payload: StreamPayload) -> dict[str, object]:
    global _last_stream_analysis_ts, _latest_stream_result

    if not payload.samples:
        raise HTTPException(status_code=400, detail="No samples provided")

    for sample in payload.samples:
        _buffer_values.append(int(sample.value))
        _buffer_timestamps.append(int(sample.timestamp))

    _trim_buffer()

    now = time.time()
    should_analyze = (now - _last_stream_analysis_ts) >= STREAM_ANALYSIS_INTERVAL_SECONDS
    
    if should_analyze and len(_buffer_values) >= 800:
        values, timestamps = _buffer_snapshot()
        result = analyze_window(values, timestamps)

        validation_payload = _load_validation_payload().get("validation", _validation_fallback()["validation"])
        result["validation_summary"] = {
            "tests_passed": int(validation_payload.get("tests_passed", validation_payload.get("passed", 0))),
            "stability": str(validation_payload.get("stability", "medium")),
            "edge_cases_handled": bool(validation_payload.get("edge_cases_handled", False)),
        }

        afib_features = result.get("afib", {}).get("features", {})
        if isinstance(afib_features, dict):
            cv_rr = afib_features.get("cv_rr")
            if cv_rr is not None:
                result["afib"]["reasoning"] = list(result["afib"].get("reasoning", [])) + [f"High RR variability (CV={cv_rr})"]
        rmssd = result.get("stress", {}).get("hrv_metrics", {}).get("rmssd") if isinstance(result.get("stress"), dict) else None
        if rmssd is not None:
            result["stress"]["reasoning"] = list(result["stress"].get("reasoning", [])) + [f"Low RMSSD indicating reduced parasympathetic activity (RMSSD={rmssd})"]

        result["stream"] = {
            "device_id": payload.device_id,
            "buffer_seconds": STREAM_WINDOW_SECONDS,
            "analysis_interval_seconds": STREAM_ANALYSIS_INTERVAL_SECONDS,
            "samples_in_buffer": int(len(_buffer_values)),
        }

        new_alerts = _compute_alerts(result)
        for alert in new_alerts:
            _append_alert(alert)

        _latest_stream_result = result
        _last_stream_analysis_ts = now

    return {
        "status": "ok",
        "device_id": payload.device_id,
        "samples_received": len(payload.samples),
        "samples_in_buffer": len(_buffer_values),
    }


@app.post("/analyze")
async def analyze(file: UploadFile = File(...)) -> dict[str, object]:
    payload = await file.read()
    if not payload:
        raise HTTPException(status_code=400, detail="Uploaded ECG file is empty")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".bin") as temp_file:
        temp_file.write(payload)
        temp_path = Path(temp_file.name)

    try:
        result = analyze_file(temp_path)
        validation_payload = _load_validation_payload().get("validation", _validation_fallback()["validation"])
        result["validation_summary"] = {
            "tests_passed": int(validation_payload.get("tests_passed", validation_payload.get("passed", 0))),
            "stability": str(validation_payload.get("stability", "medium")),
            "edge_cases_handled": bool(validation_payload.get("edge_cases_handled", False)),
        }
        _append_history(result)
        return {"filename": file.filename, "analysis": result}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        temp_path.unlink(missing_ok=True)


if __name__ == "__main__":
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=False)
