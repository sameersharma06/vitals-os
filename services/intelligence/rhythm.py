from __future__ import annotations

from typing import Dict, List

import numpy as np


def _rmssd(rr_intervals: np.ndarray) -> float:
    if rr_intervals.size < 2:
        return 0.0
    diffs = np.diff(rr_intervals)
    return float(np.sqrt(np.mean(np.square(diffs))))


def _histogram_entropy(rr_intervals: np.ndarray, bins: int = 8) -> float:
    if rr_intervals.size < 3:
        return 0.0
    hist, _ = np.histogram(rr_intervals, bins=min(bins, max(3, rr_intervals.size // 2)), density=False)
    total = np.sum(hist)
    if total == 0:
        return 0.0
    probabilities = hist.astype(np.float64) / total
    probabilities = probabilities[probabilities > 0]
    if probabilities.size == 0:
        return 0.0
    entropy = -np.sum(probabilities * np.log2(probabilities))
    max_entropy = np.log2(len(probabilities)) if len(probabilities) > 1 else 1.0
    return float(entropy / max_entropy) if max_entropy > 0 else 0.0


def _mad(rr_intervals: np.ndarray) -> float:
    if rr_intervals.size == 0:
        return 0.0
    median = np.median(rr_intervals)
    return float(np.median(np.abs(rr_intervals - median)))


def _normalize_feature(value: float, scale: float) -> float:
    if scale <= 0:
        return 0.0
    return float(np.clip(value / scale, 0.0, 1.0))


def autocorr(rr_intervals: np.ndarray) -> float:
    if rr_intervals.size < 3:
        return 0.0
    value = np.corrcoef(rr_intervals[:-1], rr_intervals[1:])[0, 1]
    if np.isnan(value):
        return 0.0
    return float(np.clip(value, -1.0, 1.0))


def _poincare(rr_intervals: np.ndarray) -> tuple[float, float]:
    if rr_intervals.size < 3:
        return 0.0, 0.0
    diff_rr = np.diff(rr_intervals)
    sd1 = float(np.std(diff_rr) / np.sqrt(2.0)) if diff_rr.size else 0.0
    sd2_base = max(1e-6, 2.0 * float(np.std(rr_intervals)) ** 2 - sd1**2)
    sd2 = float(np.sqrt(sd2_base))
    return sd1, sd2


def _label_from_probability(probability: float) -> str:
    if probability > 0.7:
        return "afib"
    if probability >= 0.4:
        return "possible-afib"
    return "normal"


def analyze_rhythm(rr_intervals: np.ndarray, signal_quality_conf: float = 1.0, noise_penalty: float = 0.0) -> Dict[str, object]:
    if rr_intervals.size == 0:
        features = {
            "std_rr": 0.0,
            "rr_std": 0.0,
            "rmssd": 0.0,
            "cv_rr": 0.0,
            "entropy": 0.0,
            "mad_rr": 0.0,
            "autocorr_rr": 0.0,
            "sd1": 0.0,
            "sd2": 0.0,
            "irregularity_score": 0.0,
        }
        return {
            "probability": 0.0,
            "afib_probability": 0.0,
            "confidence": 0.0,
            "label": "insufficient-data",
            "reasoning": ["insufficient RR intervals for rhythm analysis"],
            "features": features,
        }

    rr_std = float(np.std(rr_intervals))
    rr_mean = float(np.mean(rr_intervals))
    rmssd = _rmssd(rr_intervals)
    cv_rr = rr_std / rr_mean if rr_mean > 0 else 0.0
    entropy = _histogram_entropy(rr_intervals)
    mad_rr = _mad(rr_intervals)
    autocorr_rr = autocorr(rr_intervals)
    sd1, sd2 = _poincare(rr_intervals)

    std_norm = _normalize_feature(rr_std, 0.12)
    rmssd_norm = _normalize_feature(rmssd, 0.18)
    cv_norm = _normalize_feature(cv_rr, 0.2)
    mad_norm = _normalize_feature(mad_rr, 0.08)
    sd1_norm = _normalize_feature(sd1, 0.08)
    autocorr_component = float(np.clip((1.0 - autocorr_rr) / 2.0, 0.0, 1.0))

    score = (
        0.25 * std_norm
        + 0.20 * rmssd_norm
        + 0.15 * entropy
        + 0.10 * cv_norm
        + 0.10 * mad_norm
        + 0.10 * autocorr_component
        + 0.10 * sd1_norm
    )
    score = float(np.clip(score, 0.0, 1.0))

    probability_raw = 1.0 / (1.0 + np.exp(-4.0 * (score - 0.5)))
    probability = float(np.clip(probability_raw, 0.0, 1.0))
    label = _label_from_probability(probability)

    reasoning: List[str] = []
    if rr_std > 0.06:
        reasoning.append("high RR variability")
    if autocorr_rr < 0.35:
        reasoning.append("low temporal correlation")
    if entropy > 0.7:
        reasoning.append("non-periodic rhythm")
    if rmssd > 0.08:
        reasoning.append("irregular intervals")
    if mad_rr > 0.04:
        reasoning.append("persistent median deviation")
    if not reasoning:
        reasoning.append("stable RR pattern with preserved temporal structure")

    confidence = min(1.0, ((rr_intervals.size / 60.0) * signal_quality_conf * (1.0 - noise_penalty)))

    features = {
        "std_rr": round(rr_std, 4),
        "rr_std": round(rr_std, 4),
        "rmssd": round(rmssd, 4),
        "cv_rr": round(cv_rr, 4),
        "entropy": round(entropy, 4),
        "mad_rr": round(mad_rr, 4),
        "autocorr_rr": round(autocorr_rr, 4),
        "sd1": round(sd1, 4),
        "sd2": round(sd2, 4),
        "irregularity_score": round(score, 4),
    }

    probability_pct = round(probability * 100.0, 2)
    legacy_label = {
        "normal": "normal-rhythm",
        "possible-afib": "possible-afib",
        "afib": "afib",
    }[label]

    return {
        "probability": probability_pct,
        "afib_probability": probability_pct,
        "confidence": round(float(np.clip(confidence, 0.0, 1.0)), 3),
        "label": legacy_label,
        "reasoning": reasoning,
        "features": features,
    }
