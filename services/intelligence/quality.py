from __future__ import annotations

from typing import Dict

import numpy as np


def assess_signal_quality(raw_signal: np.ndarray, processed_signal: np.ndarray = None) -> Dict[str, float | str | Dict[str, float]]:
    if raw_signal.size == 0:
        return {
            "status": "bad",
            "confidence": 0.0,
            "features": {"variance": 0.0, "range": 0.0, "spike_ratio": 0.0, "drift_ratio": 0.0},
        }

    variance = float(np.var(raw_signal))
    signal_range = float(np.max(raw_signal) - np.min(raw_signal))

    sig_for_features = processed_signal if processed_signal is not None else raw_signal
    
    first_derivative = np.diff(sig_for_features) if sig_for_features.size > 1 else np.array([], dtype=float)
    spike_threshold = max(np.std(first_derivative) * 4.0, 2.5)
    spike_ratio = float(np.mean(np.abs(first_derivative) > spike_threshold)) if first_derivative.size else 0.0

    window = max(8, min(64, sig_for_features.size // 20 or 8))
    kernel = np.ones(window, dtype=float) / window
    trend = np.convolve(sig_for_features, kernel, mode="same") if sig_for_features.size >= window else sig_for_features.copy()
    drift_magnitude = float(np.max(trend) - np.min(trend)) if trend.size else 0.0
    sig_range_for_drift = float(np.max(sig_for_features) - np.min(sig_for_features))
    drift_ratio = drift_magnitude / (sig_range_for_drift + 1e-6) if sig_range_for_drift > 0 else 0.0

    if variance < 5.0 or signal_range < 10.0:
        status = "flatline"
        confidence = 0.0
    elif spike_ratio > 0.08 or drift_ratio > 0.55 or variance > 8000.0:
        status = "noisy"
        confidence = min(0.4, max(0.1, 0.45 - (spike_ratio * 2.2)))
    else:
        status = "good"
        confidence = max(0.8, 0.96 - (spike_ratio * 1.5) - (drift_ratio * 0.25))

    return {
        "status": status,
        "confidence": round(float(np.clip(confidence, 0.0, 1.0)), 3),
        "features": {
            "variance": round(variance, 4),
            "range": round(signal_range, 4),
            "spike_ratio": round(spike_ratio, 4),
            "drift_ratio": round(drift_ratio, 4),
        },
    }
