from __future__ import annotations

from typing import Dict, List

import neurokit2 as nk
import numpy as np


def detect_r_peaks(signal: np.ndarray, sample_rate: float) -> np.ndarray:
    cleaned = nk.ecg_clean(signal, sampling_rate=sample_rate, method="neurokit")
    _, info = nk.ecg_peaks(cleaned, sampling_rate=sample_rate)
    peaks = info.get("ECG_R_Peaks")
    if peaks is None or len(peaks) == 0:
        return np.array([], dtype=int)
    return np.asarray(peaks, dtype=int)


def compute_rr_intervals(r_peaks: np.ndarray, timestamps: np.ndarray | None = None, sample_rate: float = 250.0) -> np.ndarray:
    if r_peaks.size < 2:
        return np.array([], dtype=float)
    if timestamps is not None and timestamps.size > int(r_peaks.max()):
        rr_microseconds = np.diff(timestamps[r_peaks]).astype(np.float64)
        return rr_microseconds / 1_000_000.0
    return np.diff(r_peaks).astype(np.float64) / sample_rate


def compute_bpm(rr_intervals_seconds: np.ndarray) -> float:
    if rr_intervals_seconds.size == 0:
        return 0.0
    mean_rr = float(np.mean(rr_intervals_seconds))
    if mean_rr <= 0:
        return 0.0
    return 60.0 / mean_rr


def summarize_r_peaks(r_peaks: np.ndarray, rr_intervals_seconds: np.ndarray, bpm: float) -> Dict[str, List[float] | float | List[int]]:
    return {
        "r_peaks": r_peaks.astype(int).tolist(),
        "rr_intervals": np.round(rr_intervals_seconds, 4).tolist(),
        "heart_rate": round(float(bpm), 2),
    }
