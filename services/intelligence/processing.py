from __future__ import annotations

import numpy as np
from scipy.signal import butter, filtfilt


def _safe_filtfilt(b: np.ndarray, a: np.ndarray, signal: np.ndarray) -> np.ndarray:
    padlen = 3 * max(len(a), len(b))
    if signal.size <= padlen:
        return signal.copy()
    return filtfilt(b, a, signal)


def bandpass_filter(signal: np.ndarray, sample_rate: float, lowcut: float = 0.5, highcut: float = 40.0, order: int = 3) -> np.ndarray:
    nyquist = 0.5 * sample_rate
    low = max(lowcut / nyquist, 1e-5)
    high = min(highcut / nyquist, 0.999)
    if low >= high:
        raise ValueError("Invalid bandpass configuration")
    b, a = butter(order, [low, high], btype="band")
    return _safe_filtfilt(b, a, signal)


def remove_baseline_wander(signal: np.ndarray, sample_rate: float, cutoff: float = 0.5, order: int = 2) -> np.ndarray:
    nyquist = 0.5 * sample_rate
    normalized_cutoff = min(cutoff / nyquist, 0.999)
    b, a = butter(order, normalized_cutoff, btype="high")
    return _safe_filtfilt(b, a, signal)


def normalize_signal(signal: np.ndarray) -> np.ndarray:
    std = np.std(signal)
    if std == 0:
        return np.zeros_like(signal)
    return (signal - np.mean(signal)) / std


def preprocess_ecg(signal: np.ndarray, sample_rate: float) -> np.ndarray:
    filtered = bandpass_filter(signal, sample_rate)
    detrended = remove_baseline_wander(filtered, sample_rate)
    return normalize_signal(detrended)
