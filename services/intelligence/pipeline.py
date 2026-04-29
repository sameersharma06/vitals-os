from __future__ import annotations

from pathlib import Path
from typing import Dict

import json
import math
import numpy as np

try:
    from .parser import parse_ecg_binary
    from .processing import preprocess_ecg
    from .quality import assess_signal_quality
    from .rpeak import compute_bpm, compute_rr_intervals, detect_r_peaks
    from .rhythm import analyze_rhythm
    from .segmentation import segment_rhythm
    from .stress import compute_hrv_metrics, score_stress
except ImportError:  # pragma: no cover
    from parser import parse_ecg_binary
    from processing import preprocess_ecg
    from quality import assess_signal_quality
    from rpeak import compute_bpm, compute_rr_intervals, detect_r_peaks
    from rhythm import analyze_rhythm
    from segmentation import segment_rhythm
    from stress import compute_hrv_metrics, score_stress

VALIDATION_SUMMARY_PATH = Path(__file__).with_name("test_suite") / "latest_validation_summary.json"
LATEST_ANALYSIS_PATH = Path(__file__).with_name("latest_analysis.json")


def _sanitize_dict(obj):
    if isinstance(obj, dict):
        return {k: _sanitize_dict(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_sanitize_dict(v) for v in obj]
    elif isinstance(obj, float):
        if not np.isfinite(obj):
            return None
        return obj
    return obj

def infer_sample_rate(timestamps: np.ndarray) -> dict[str, object]:
    if timestamps.size < 2:
        return {"rate_hz": 250.0, "stability": "STABLE"}
    diffs = np.diff(timestamps).astype(np.float64)
    positive_diffs = diffs[diffs > 0]
    if positive_diffs.size == 0:
        return {"rate_hz": 250.0, "stability": "STABLE"}
    
    mean_diff = float(np.mean(positive_diffs))
    if mean_diff <= 0:
        return {"rate_hz": 250.0, "stability": "STABLE"}
        
    if mean_diff < 10:
        rate_hz = float(round(1.0 / mean_diff, 2))
    else:
        rate_hz = float(round(1_000_000.0 / mean_diff, 2))
        
    std_diff = float(np.std(positive_diffs))
    
    cv_diff = std_diff / mean_diff if mean_diff > 0 else 0.0
    stability = "IRREGULAR" if cv_diff > 0.05 else "STABLE"
    
    return {"rate_hz": rate_hz, "stability": stability}


def _noise_penalty(signal_quality: Dict[str, object]) -> float:
    status = str(signal_quality.get("status", "good"))
    quality_conf = float(signal_quality.get("confidence", 1.0))
    if status == "bad":
        return 0.8
    if status == "noisy":
        return min(0.6, 1.0 - quality_conf)
    return max(0.02, (1.0 - quality_conf) * 0.25)


def _risk_level(score: float) -> str:
    if score > 0.6:
        return "high"
    if score >= 0.3:
        return "moderate"
    return "low"


def _load_validation_fallback() -> Dict[str, object]:
    if not VALIDATION_SUMMARY_PATH.exists():
        return {"tests_passed": 0, "stability": "unknown", "edge_cases_handled": False}
    payload = json.loads(VALIDATION_SUMMARY_PATH.read_text())
    validation = payload.get("validation", {})
    stability = str(validation.get("stability", "unknown"))
    stability_map = {"high": "high", "moderate": "medium", "low": "low"}
    return {
        "tests_passed": int(validation.get("passed", 0)),
        "stability": stability_map.get(stability, stability),
        "edge_cases_handled": bool(validation.get("edge_cases_handled", False)),
    }


def _segment_variability(segments: list[dict[str, object]]) -> float:
    if not segments:
        return 1.0
    probs = [float(segment.get("probability", 0.0)) / 100.0 for segment in segments]
    if len(probs) < 2:
        return 0.0
    return float(np.clip(np.std(np.asarray(probs, dtype=float)), 0.0, 1.0))


def _trust_level(score: float) -> str:
    if score > 0.75:
        return "high"
    if score > 0.45:
        return "moderate"
    return "low"


def _calc_rr_metrics(rr_intervals: list[float]) -> dict[str, float]:
    if not rr_intervals or len(rr_intervals) < 2:
        return {"sdnn": 0.0, "rmssd": 0.0, "cv": 0.0}
    rr = np.array(rr_intervals)
    mean_rr = float(np.mean(rr))
    sdnn = float(np.std(rr))
    diffs = np.diff(rr)
    rmssd = float(np.sqrt(np.mean(diffs**2)))
    cv = sdnn / mean_rr if mean_rr > 0 else 0.0
    return {"sdnn": round(sdnn, 4), "rmssd": round(rmssd, 4), "cv": round(cv, 4)}


def _calc_entropy(rr_intervals: list[float]) -> dict[str, float]:
    if not rr_intervals or len(rr_intervals) < 2:
        return {"raw": 0.0, "normalized": 0.0}
    
    bins = {}
    for r in rr_intervals:
        k = int(np.floor(r * 20))
        bins[k] = bins.get(k, 0) + 1
    
    total = len(rr_intervals)
    ent = 0.0
    for count in bins.values():
        p = count / total
        ent -= p * np.log2(p)
        
    max_ent = np.log2(len(bins)) if len(bins) > 1 else 1.0
    norm_ent = ent / max_ent if max_ent > 0 else 0.0
    return {"raw": round(ent, 4), "normalized": round(norm_ent, 4)}


def _calc_rr_integrity(rr_intervals: list[float]) -> dict[str, object]:
    if not rr_intervals:
        return {"valid_pct": 0.0, "status": "INVALID", "outliers": 0, "relative_jumps": 0, "missing_beats": 0}
    
    rr = np.array(rr_intervals)
    median_rr = float(np.median(rr)) if rr.size > 0 else 0.0
    
    valid_count = 0
    outliers = 0
    relative_jumps = 0
    missing_beats = 0
    
    for i, r in enumerate(rr_intervals):
        is_valid = True
        
        if r < 0.3 or r > 2.0:
            is_valid = False
            outliers += 1
            
        if r > 1.5 * median_rr and median_rr > 0:
            is_valid = False
            missing_beats += 1
            
        if i > 0:
            prev_r = rr_intervals[i-1]
            if prev_r > 0:
                delta_rel = abs(r - prev_r) / prev_r
                if delta_rel > 0.3:
                    is_valid = False
                    relative_jumps += 1
                    
        if is_valid:
            valid_count += 1
            
    pct = float(np.clip((valid_count / len(rr_intervals)) * 100, 0, 100))
    status = "STABLE" if pct > 90 else "DEGRADED" if pct > 75 else "INVALID"
    
    return {
        "valid_pct": round(pct, 2), 
        "status": status, 
        "outliers": outliers, 
        "relative_jumps": relative_jumps,
        "missing_beats": missing_beats
    }


def _calc_feature_agreement(rr_metrics: dict, entropy: dict, integrity: dict, mean_rr: float) -> dict[str, object]:
    if float(integrity.get("valid_pct", 0.0)) < 75.0:
        return {"score": 0.0, "status": "CONFLICTING", "reason": "Data integrity compromised"}
        
    sdnn = float(rr_metrics.get("sdnn", 0))
    rmssd = float(rr_metrics.get("rmssd", 0))
    cv = float(rr_metrics.get("cv", 0))
    norm_ent = float(entropy.get("normalized", 0))
    
    scale = max(mean_rr * 0.2, 1e-6)
    
    sdnn_norm = float(np.clip(sdnn / scale, 0, 1))
    rmssd_norm = float(np.clip(rmssd / scale, 0, 1))
    cv_norm = float(np.clip(cv / 0.5, 0, 1))
    entropy_norm = float(np.clip(norm_ent, 0, 1))
    
    score = (
        0.3 * sdnn_norm +
        0.25 * rmssd_norm +
        0.25 * entropy_norm +
        0.2 * cv_norm
    )
    score = float(np.clip(score, 0, 1))
    
    if (sdnn_norm > 0.7 and entropy_norm < 0.3) or (sdnn_norm < 0.3 and entropy_norm > 0.7):
        return {"score": round(score, 3), "status": "CONFLICTING", "reason": "Inconsistent variability vs entropy"}
    
    if score > 0.7:
        status = "STRONG"
        reason = "Multiple temporal metrics consistently irregular"
    elif score >= 0.4:
        status = "MODERATE"
        reason = "Partial feature convergence"
    else:
        status = "WEAK"
        reason = "Features predominantly nominal"
        
    return {"score": round(score, 3), "status": status, "reason": reason}


def _calc_system_confidence(integrity: dict, agreement: dict, temporal_stability: float = 0.5) -> dict[str, object]:
    # to be replaced by API temporal input
    valid_pct_norm = float(integrity.get("valid_pct", 0)) / 100.0
    agreement_score = float(agreement.get("score", 0))
    
    valid_pct_norm = float(np.clip(valid_pct_norm, 0, 1))
    agreement_score = float(np.clip(agreement_score, 0, 1))
    temporal_stability = float(np.clip(temporal_stability, 0, 1))
    
    confidence = (0.4 * valid_pct_norm) + (0.3 * agreement_score) + (0.3 * temporal_stability)
    confidence = float(np.clip(confidence, 0, 1))
    
    if confidence > 0.8:
        level = "HIGH"
    elif confidence > 0.5:
        level = "MODERATE"
    else:
        level = "LOW"
        
    return {"score": round(confidence, 3), "level": level}


def analyze_window(ecg_values: np.ndarray, timestamps: np.ndarray) -> Dict[str, object]:
    sampling_info = infer_sample_rate(timestamps)
    sample_rate = float(sampling_info.get("rate_hz", 250.0))
    
    processed = preprocess_ecg(ecg_values, sample_rate)
    r_peaks = detect_r_peaks(processed, sample_rate)
    rr_intervals = compute_rr_intervals(r_peaks, timestamps=timestamps, sample_rate=sample_rate)
    heart_rate = compute_bpm(rr_intervals)

    signal_quality = assess_signal_quality(ecg_values, processed)
    quality_conf = float(signal_quality["confidence"])
    noise_penalty = _noise_penalty(signal_quality)

    rhythm = analyze_rhythm(rr_intervals, signal_quality_conf=quality_conf, noise_penalty=noise_penalty)
    if signal_quality["status"] == "flatline":
        rhythm["probability"] = 0.0
        rhythm["afib_probability"] = 0.0
        rhythm["confidence"] = 0.0
        rhythm["reasoning"] = list(rhythm["reasoning"]) + ["flatline suppressed arrhythmia detection"]
    elif signal_quality["status"] in ("bad", "noisy"):
        reduced_prob = float(rhythm["probability"]) * 0.3
        rhythm["probability"] = round(reduced_prob, 2)
        rhythm["afib_probability"] = round(reduced_prob, 2)
        rhythm["confidence"] = round(float(rhythm["confidence"]) * 0.2, 3)
        rhythm["reasoning"] = list(rhythm["reasoning"]) + ["signal quality reduced arrhythmia certainty"]

    segments = segment_rhythm(
        rr_intervals,
        r_peaks,
        sample_rate,
        signal_quality_conf=quality_conf,
        noise_penalty=noise_penalty,
    )
    stress_metrics = compute_hrv_metrics(rr_intervals)
    stress = score_stress(stress_metrics, heart_rate)

    afib_prob_ratio = float(rhythm["probability"]) / 100.0
    risk_score = float(
        np.clip(
            (0.5 * afib_prob_ratio) + (0.3 * (float(stress["score"]) / 100.0)) + (0.2 * (1.0 - quality_conf)),
            0.0,
            1.0,
        )
    )
    risk = {
        "score": round(risk_score, 4),
        "level": _risk_level(risk_score),
    }

    variability_of_segments = _segment_variability(segments)
    feature_consistency = 1.0 - variability_of_segments
    trust_score = (0.4 * quality_conf) + (0.3 * float(rhythm["confidence"])) + (0.3 * feature_consistency)
    
    if signal_quality["status"] in ("flatline", "noisy", "bad"):
        trust_score = min(trust_score, 0.3)
        
    trust = {
        "level": _trust_level(trust_score),
        "score": round(float(np.clip(trust_score, 0.0, 1.0)), 4),
        "based_on": ["signal_quality", "temporal_stability", "feature_consistency"],
    }

    duration_seconds = round(float(ecg_values.size / sample_rate), 2) if sample_rate else 0.0
    validation_summary = _load_validation_fallback()

    rr_intervals_list = [float(x) for x in rr_intervals]
    mean_rr = float(np.mean(rr_intervals_list)) if rr_intervals_list else 0.0
    rr_metrics = _calc_rr_metrics(rr_intervals_list)
    entropy_metrics = _calc_entropy(rr_intervals_list)
    rr_integrity = _calc_rr_integrity(rr_intervals_list)
    feature_agreement = _calc_feature_agreement(rr_metrics, entropy_metrics, rr_integrity, mean_rr)
    system_confidence = _calc_system_confidence(rr_integrity, feature_agreement)
    
    internal_failures = []
    if float(rr_integrity.get("valid_pct", 0)) < 80:
        internal_failures.append("rr_integrity_low")
    if feature_agreement.get("status") == "CONFLICTING":
        internal_failures.append("feature_conflict")
    if sampling_info.get("stability") == "IRREGULAR":
        internal_failures.append("sampling_irregular")

    result = {
        "sampling": sampling_info,
        "sample_rate_hz": sample_rate,
        "heart_rate": round(float(heart_rate), 2),
        "rr_metrics": rr_metrics,
        "entropy": entropy_metrics,
        "rr_integrity": rr_integrity,
        "feature_agreement": feature_agreement,
        "system_confidence": system_confidence,
        "internal_failure_flags": internal_failures,
        "rr_intervals": np.round(rr_intervals, 4).tolist(),
        "r_peaks": r_peaks.astype(int).tolist(),
        "signal_quality": signal_quality,
        "signal_quality_score": signal_quality["confidence"],
        "afib": rhythm,
        "segments": segments,
        "stress": stress,
        "risk": risk,
        "trust": trust,
        "validation_summary": validation_summary,
        "samples": {
            "count": int(ecg_values.size),
            "duration_seconds": duration_seconds,
        },
    }

    afib_prob_val = float(result["afib"]["probability"])
    if afib_prob_val > 1.0:
        afib_prob_val /= 100.0

    if result["signal_quality"]["status"] == "good" and afib_prob_val < 0.5:
        result["trust"]["level"] = "high"
    elif result["signal_quality"]["status"] == "good":
        result["trust"]["level"] = "moderate"
    else:
        result["trust"]["level"] = "low"

    if afib_prob_val > 0.7:
        result["afib"]["confidence"] = max(float(result["afib"]["confidence"]), 0.6)

    if result["signal_quality"]["status"] == "flatline":
        result["afib"]["confidence"] = 0.0

    for seg in result["segments"]:
        if result["signal_quality"]["status"] == "flatline":
            seg["rhythm"] = "flatline"
            seg["probability"] = 0.0

    return _sanitize_dict(result)


def analyze_file(file_path: str | Path) -> Dict[str, object]:
    ecg_values, timestamps = parse_ecg_binary(file_path)
    result = analyze_window(ecg_values, timestamps)
    LATEST_ANALYSIS_PATH.write_text(json.dumps(result, indent=2))
    return result
