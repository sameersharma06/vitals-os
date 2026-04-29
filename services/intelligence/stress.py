from __future__ import annotations

from typing import Dict, List

import numpy as np


def compute_hrv_metrics(rr_intervals: np.ndarray) -> Dict[str, float]:
    if rr_intervals.size == 0:
        return {"rmssd": 0.0, "sdnn": 0.0, "pnn50": 0.0}

    rr_ms = rr_intervals * 1000.0
    diffs = np.diff(rr_ms)
    rmssd = float(np.sqrt(np.mean(np.square(diffs)))) if diffs.size else 0.0
    sdnn = float(np.std(rr_ms))
    pnn50 = float(np.mean(np.abs(diffs) > 50.0)) if diffs.size else 0.0
    return {
        "rmssd": round(rmssd / 1000.0, 4),
        "sdnn": round(sdnn / 1000.0, 4),
        "pnn50": round(pnn50, 4),
    }


def score_stress(hrv_metrics: Dict[str, float], average_hr: float) -> Dict[str, object]:
    rmssd = float(hrv_metrics["rmssd"])
    sdnn = float(hrv_metrics["sdnn"])
    pnn50 = float(hrv_metrics["pnn50"])
    hr_mean = float(average_hr)

    rmssd_norm = min(rmssd / 0.12, 1.0)
    sdnn_norm = min(sdnn / 0.1, 1.0)
    stress = 100.0 * (1.0 - (0.5 * rmssd_norm + 0.3 * sdnn_norm + 0.2 * pnn50))
    stress += max(0.0, (hr_mean - 80.0) * 0.5)
    score = round(float(np.clip(stress, 0.0, 100.0)), 2)

    if score >= 67:
        state = "high"
    elif score >= 34:
        state = "moderate"
    else:
        state = "low"

    reasoning: List[str] = []
    if rmssd < 0.03:
        reasoning.append("low variability")
    if sdnn < 0.04:
        reasoning.append("reduced long-term variability")
    if hr_mean > 90:
        reasoning.append("elevated heart rate")
    if pnn50 < 0.08:
        reasoning.append("limited recovery dynamics")
    if not reasoning:
        reasoning.append("normalized HRV profile remains balanced")

    return {
        "score": score,
        "stress_score": score,
        "state": state,
        "stress_state": state,
        "reasoning": reasoning,
        "hrv_metrics": {
            "rmssd": round(rmssd, 4),
            "sdnn": round(sdnn, 4),
            "pnn50": round(pnn50, 4),
            "average_hr": round(hr_mean, 2),
            "rmssd_norm": round(rmssd_norm, 4),
            "sdnn_norm": round(sdnn_norm, 4),
        },
    }
