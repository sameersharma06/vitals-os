from __future__ import annotations

from typing import Dict, List

import numpy as np

try:
    from .rhythm import analyze_rhythm
    from .utils_temporal import smooth_probs
except ImportError:  # pragma: no cover
    from rhythm import analyze_rhythm
    from utils_temporal import smooth_probs


WINDOW_SECONDS = 9.0
OVERLAP_RATIO = 0.5


def _label_from_probability(probability: float) -> str:
    if probability > 0.7:
        return "afib"
    if probability >= 0.4:
        return "possible-afib"
    return "normal"


def segment_rhythm(
    rr_intervals: np.ndarray,
    r_peaks: np.ndarray,
    sample_rate: float,
    window_seconds: float = WINDOW_SECONDS,
    signal_quality_conf: float = 1.0,
    noise_penalty: float = 0.0,
) -> List[Dict[str, float | str]]:
    if rr_intervals.size == 0 or r_peaks.size < 2:
        return []

    peak_times = r_peaks.astype(np.float64) / sample_rate
    interval_start_times = peak_times[:-1]
    total_duration = float(peak_times[-1]) if peak_times.size else 0.0
    if total_duration <= 0:
        return []

    step = max(window_seconds * (1.0 - OVERLAP_RATIO), 1.0)
    raw_segments: List[Dict[str, float | str]] = []
    raw_probs: List[float] = []

    start = 0.0
    while start < total_duration:
        end = min(start + window_seconds, total_duration)
        mask = (interval_start_times >= start) & (interval_start_times < end)
        window_rr = rr_intervals[mask]
        if window_rr.size == 0:
            start += step
            continue

        analysis = analyze_rhythm(window_rr, signal_quality_conf=signal_quality_conf, noise_penalty=noise_penalty)
        probability = float(analysis["probability"]) / 100.0
        raw_probs.append(probability)
        raw_segments.append(
            {
                "start": round(start, 2),
                "end": round(end, 2),
                "rhythm": _label_from_probability(probability),
                "probability": round(probability * 100.0, 2),
                "confidence": float(analysis["confidence"]),
            }
        )
        if end >= total_duration:
            break
        start += step

    if not raw_segments:
        return []

    smoothed = smooth_probs(raw_probs, window=3)
    stable_segments: List[Dict[str, float | str]] = []
    previous_label = "normal"
    for idx, segment in enumerate(raw_segments):
        probability = float(np.clip(smoothed[idx], 0.0, 1.0))
        label = _label_from_probability(probability)
        if previous_label == "afib" and probability > 0.5:
            label = "afib"
        elif previous_label == "normal" and probability < 0.5:
            label = "normal"
        elif previous_label == "possible-afib" and 0.45 <= probability <= 0.65:
            label = "possible-afib"

        stable_segment = {
            "start": segment["start"],
            "end": segment["end"],
            "rhythm": label,
            "probability": round(probability * 100.0, 2),
            "confidence": segment["confidence"],
        }
        stable_segments.append(stable_segment)
        previous_label = label

    return stable_segments
