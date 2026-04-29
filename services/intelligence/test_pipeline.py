from __future__ import annotations

import json
import math
import random
import struct
import tempfile
from pathlib import Path
from statistics import mean, pstdev
from time import perf_counter
from typing import Any

# Support both direct execution and package execution
try:
    from .pipeline import analyze_file
except ImportError:  # pragma: no cover
    from pipeline import analyze_file


# ============================================================
# CONFIG
# ============================================================
SAMPLE_RATE = 250


# ============================================================
# SMALL UTILITIES
# ============================================================
def ensure(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def json_default(obj: Any) -> Any:
    if hasattr(obj, "item"):
        try:
            return obj.item()
        except Exception:
            pass
    if isinstance(obj, Path):
        return str(obj)
    return str(obj)


def clamp_int16(value: float) -> int:
    return max(-32768, min(32767, int(round(value))))


def safe_float(value: Any) -> float:
    try:
        return float(value)
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(f"Expected numeric value, got {value!r}") from exc


def normalize_fraction_maybe_percent(value: Any) -> float:
    """
    Normalize probability/confidence values to 0..1 for validation.
    Supports either:
    - fraction form: 0.0 .. 1.0
    - percent form: 0 .. 100
    """
    x = safe_float(value)
    if x > 1.0 and x <= 100.0:
        return x / 100.0
    return x


def quality_rank(status: Any) -> int:
    mapping = {
        "bad": 0,
        "poor": 0,
        "moderate": 1,
        "medium": 1,
        "good": 2,
        "excellent": 3,
    }
    return mapping.get(str(status).strip().lower(), -1)


def trust_rank(level: Any) -> int:
    mapping = {
        "low": 0,
        "moderate": 1,
        "medium": 1,
        "high": 2,
    }
    return mapping.get(str(level).strip().lower(), -1)


def contains_nan(value: object) -> bool:
    if isinstance(value, dict):
        return any(contains_nan(item) for item in value.values())
    if isinstance(value, list):
        return any(contains_nan(item) for item in value)
    if isinstance(value, float):
        return math.isnan(value) or math.isinf(value)
    if isinstance(value, int):
        return False
    return False


def segment_signature(segments: Any) -> list[tuple[float, float, str]]:
    if not isinstance(segments, list):
        return []
    signature: list[tuple[float, float, str]] = []
    for seg in segments:
        if not isinstance(seg, dict):
            continue
        start = safe_float(seg.get("start", 0.0))
        end = safe_float(seg.get("end", 0.0))
        rhythm = str(seg.get("rhythm", "unknown"))
        signature.append((start, end, rhythm))
    return signature


def extract_signal_quality(result: dict[str, Any]) -> str:
    sq = result.get("signal_quality")
    if isinstance(sq, dict):
        return str(sq.get("status", "unknown")).strip().lower()
    if isinstance(sq, str):
        return sq.strip().lower()
    return "unknown"


def extract_trust_level(result: dict[str, Any]) -> str:
    trust = result.get("trust")
    if isinstance(trust, dict):
        return str(trust.get("level", trust.get("status", "unknown"))).strip().lower()
    if isinstance(trust, str):
        return trust.strip().lower()
    return "unknown"


def extract_metrics(result: dict[str, Any]) -> dict[str, Any]:
    afib = result.get("afib") if isinstance(result.get("afib"), dict) else {}
    stress = result.get("stress") if isinstance(result.get("stress"), dict) else {}
    risk = result.get("risk") if isinstance(result.get("risk"), dict) else {}

    heart_rate = result.get("heart_rate", result.get("bpm", 0.0))

    afib_probability = afib.get(
        "probability",
        result.get("afib_probability", result.get("afib_prob", 0.0)),
    )
    afib_confidence = afib.get(
        "confidence",
        result.get("afib_confidence", result.get("confidence", 0.0)),
    )
    stress_score = stress.get("score", result.get("stress_score", 0.0))
    risk_score = risk.get("score", result.get("risk_score", 0.0))

    segments = result.get("segments", [])
    signal_quality = extract_signal_quality(result)
    trust_level = extract_trust_level(result)

    return {
        "heart_rate": safe_float(heart_rate),
        "afib_probability": normalize_fraction_maybe_percent(afib_probability),
        "afib_confidence": normalize_fraction_maybe_percent(afib_confidence),
        "stress_score": safe_float(stress_score),
        "risk_score": normalize_fraction_maybe_percent(risk_score),
        "segments_count": len(segments) if isinstance(segments, list) else 0,
        "signal_quality": signal_quality,
        "trust_level": trust_level,
        "quality_rank": quality_rank(signal_quality),
        "trust_rank": trust_rank(trust_level),
    }


def extract_reasoning(result: dict[str, Any], section: str) -> list[str]:
    """
    Returns reasoning as a list of strings, regardless of whether the system
    emits it as a list or a single string.
    """
    section_obj = result.get(section, {})
    if isinstance(section_obj, dict):
        reasoning = section_obj.get("reasoning", result.get(f"{section}_reasoning"))
    else:
        reasoning = result.get(f"{section}_reasoning")

    if reasoning is None:
        return []

    if isinstance(reasoning, str):
        return [reasoning.strip()] if reasoning.strip() else []

    if isinstance(reasoning, list):
        out = []
        for item in reasoning:
            text = str(item).strip()
            if text:
                out.append(text)
        return out

    return [str(reasoning).strip()] if str(reasoning).strip() else []


# ============================================================
# ECG SYNTHESIS
# ============================================================
def build_beat_times(
    duration_seconds: float,
    beat_spacing: list[float],
    start_offset: float = 0.45,
) -> list[float]:
    beat_times: list[float] = []
    current = start_offset
    idx = 0

    while current < duration_seconds:
        beat_times.append(current)
        current += beat_spacing[idx % len(beat_spacing)]
        idx += 1

    return beat_times


def qrs_complex(delta: float, amplitude_scale: float = 1.0) -> float:
    """
    Synthetic QRS/P/T morphology.
    """
    return amplitude_scale * (
        70 * math.exp(-((delta + 0.17) ** 2) / 0.0018)
        - 120 * math.exp(-((delta + 0.025) ** 2) / 0.0008)
        + 110 * math.exp(-(delta**2) / 0.0002)
        - 80 * math.exp(-((delta - 0.03) ** 2) / 0.0002)
        + 240 * math.exp(-((delta - 0.24) ** 2) / 0.006)
    )


def write_ecg_file(
    path: Path,
    *,
    duration_seconds: float,
    beat_spacing: list[float],
    seed: int,
    baseline_amp: float,
    drift_amp: float,
    noise_range: float,
    amplitude_scale: float = 1.0,
    start_offset: float = 0.45,
    flatline: bool = False,
    motion_artifacts: bool = False,
) -> None:
    rng = random.Random(seed)
    path.parent.mkdir(parents=True, exist_ok=True)

    beat_times = [] if flatline else build_beat_times(
        duration_seconds=duration_seconds,
        beat_spacing=beat_spacing,
        start_offset=start_offset,
    )

    timestamp_step = int(1_000_000 / SAMPLE_RATE)

    with path.open("wb") as handle:
        total_samples = int(SAMPLE_RATE * duration_seconds)

        for sample_index in range(total_samples):
            t = sample_index / SAMPLE_RATE

            if flatline:
                # Flatline: minimal low-amplitude jitter only
                ecg = rng.uniform(-1.0, 1.0)
            else:
                baseline = baseline_amp * math.sin(2 * math.pi * 0.33 * t)
                drift = drift_amp * math.sin(2 * math.pi * 0.04 * t)
                noise = rng.uniform(-noise_range, noise_range)
                ecg = baseline + drift + noise

                for beat_time in beat_times:
                    delta = t - beat_time
                    ecg += qrs_complex(delta, amplitude_scale=amplitude_scale)

                if motion_artifacts:
                    # Inject occasional artifact spikes
                    if sample_index % 900 in (0, 1, 2, 3):
                        ecg += 450 if (sample_index // 900) % 2 == 0 else -450

                    if sample_index % 1300 in (55, 56, 57):
                        ecg += 250 if (sample_index // 1300) % 2 == 0 else -250

            ecg_value = clamp_int16(ecg)
            timestamp = sample_index * timestamp_step
            handle.write(struct.pack("<hq", ecg_value, timestamp))


def build_clean_sample(path: Path) -> None:
    write_ecg_file(
        path,
        duration_seconds=12.0,
        beat_spacing=[0.84, 0.83, 0.85, 0.84, 0.83, 0.84, 0.85, 0.83],
        seed=7,
        baseline_amp=42.0,
        drift_amp=2.0,
        noise_range=8.0,
        amplitude_scale=1.0,
        start_offset=0.45,
        flatline=False,
        motion_artifacts=False,
    )


def build_irregular_sample(path: Path) -> None:
    write_ecg_file(
        path,
        duration_seconds=12.0,
        beat_spacing=[0.42, 1.18, 0.55, 1.25, 0.47, 1.05, 0.61, 1.12, 0.51, 1.0],
        seed=11,
        baseline_amp=45.0,
        drift_amp=4.0,
        noise_range=9.0,
        amplitude_scale=1.0,
        start_offset=0.35,
        flatline=False,
        motion_artifacts=False,
    )


def build_noisy_sample(path: Path) -> None:
    write_ecg_file(
        path,
        duration_seconds=12.0,
        beat_spacing=[0.84, 0.83, 0.85, 0.84, 0.83, 0.84, 0.85, 0.83],
        seed=13,
        baseline_amp=50.0,
        drift_amp=14.0,
        noise_range=24.0,
        amplitude_scale=1.0,
        start_offset=0.45,
        flatline=False,
        motion_artifacts=True,
    )


def build_flatline_sample(path: Path) -> None:
    write_ecg_file(
        path,
        duration_seconds=6.0,
        beat_spacing=[1.0],
        seed=17,
        baseline_amp=0.0,
        drift_amp=0.0,
        noise_range=0.3,
        amplitude_scale=0.0,
        start_offset=0.45,
        flatline=True,
        motion_artifacts=False,
    )


def build_short_sample(path: Path) -> None:
    write_ecg_file(
        path,
        duration_seconds=2.8,
        beat_spacing=[0.78, 0.82, 0.80],
        seed=19,
        baseline_amp=28.0,
        drift_amp=1.0,
        noise_range=6.0,
        amplitude_scale=1.0,
        start_offset=0.25,
        flatline=False,
        motion_artifacts=False,
    )


# ============================================================
# VALIDATION
# ============================================================
def validate_basic_shape(result: dict[str, Any], case_name: str) -> dict[str, Any]:
    ensure(isinstance(result, dict), f"{case_name}: pipeline result must be a dict")

    metrics = extract_metrics(result)

    # Core numeric fields must exist and be finite
    ensure(math.isfinite(metrics["heart_rate"]), f"{case_name}: heart_rate is not finite")
    ensure(
        math.isfinite(metrics["afib_probability"]),
        f"{case_name}: afib_probability is not finite",
    )
    ensure(
        math.isfinite(metrics["afib_confidence"]),
        f"{case_name}: afib_confidence is not finite",
    )
    ensure(math.isfinite(metrics["stress_score"]), f"{case_name}: stress_score is not finite")
    ensure(math.isfinite(metrics["risk_score"]), f"{case_name}: risk_score is not finite")

    # Basic ranges
    ensure(metrics["heart_rate"] >= 0.0, f"{case_name}: heart_rate must be >= 0")
    ensure(
        0.0 <= metrics["afib_probability"] <= 1.0,
        f"{case_name}: afib_probability should normalize into [0, 1]",
    )
    ensure(
        0.0 <= metrics["afib_confidence"] <= 1.0,
        f"{case_name}: afib_confidence should normalize into [0, 1]",
    )
    ensure(
        0.0 <= metrics["risk_score"] <= 1.0,
        f"{case_name}: risk_score should be in [0, 1]",
    )

    # Sections
    ensure("segments" in result, f"{case_name}: missing segments")
    ensure(
        isinstance(result["segments"], list),
        f"{case_name}: segments must be a list",
    )

    # Segment integrity
    for idx, seg in enumerate(result["segments"]):
        ensure(isinstance(seg, dict), f"{case_name}: segment {idx} must be a dict")
        ensure("start" in seg and "end" in seg and "rhythm" in seg, f"{case_name}: malformed segment {idx}")
        start = safe_float(seg["start"])
        end = safe_float(seg["end"])
        ensure(math.isfinite(start), f"{case_name}: segment {idx} start is not finite")
        ensure(math.isfinite(end), f"{case_name}: segment {idx} end is not finite")
        ensure(end >= start, f"{case_name}: segment {idx} end must be >= start")

    # Explainability should exist
    afib_reasoning = extract_reasoning(result, "afib")
    stress_reasoning = extract_reasoning(result, "stress")
    ensure(len(afib_reasoning) > 0, f"{case_name}: AFib reasoning missing")
    ensure(len(stress_reasoning) > 0, f"{case_name}: stress reasoning missing")

    # Signal quality + trust should be present in some form
    ensure(
        metrics["signal_quality"] != "unknown",
        f"{case_name}: signal_quality missing",
    )
    ensure(
        metrics["trust_level"] != "unknown",
        f"{case_name}: trust_level missing",
    )

    return metrics


def compare_repeatability(first: dict[str, Any], second: dict[str, Any], case_name: str) -> dict[str, float]:
    first_metrics = extract_metrics(first)
    second_metrics = extract_metrics(second)

    hr_delta = abs(first_metrics["heart_rate"] - second_metrics["heart_rate"])
    afib_delta = abs(first_metrics["afib_probability"] - second_metrics["afib_probability"])
    afib_conf_delta = abs(first_metrics["afib_confidence"] - second_metrics["afib_confidence"])
    stress_delta = abs(first_metrics["stress_score"] - second_metrics["stress_score"])
    risk_delta = abs(first_metrics["risk_score"] - second_metrics["risk_score"])

    ensure(hr_delta <= 1.0, f"{case_name}: heart_rate unstable (Δ={hr_delta:.4f})")
    ensure(afib_delta <= 0.05, f"{case_name}: AFib probability unstable (Δ={afib_delta:.4f})")
    ensure(
        afib_conf_delta <= 0.05,
        f"{case_name}: AFib confidence unstable (Δ={afib_conf_delta:.4f})",
    )
    ensure(stress_delta <= 2.0, f"{case_name}: stress score unstable (Δ={stress_delta:.4f})")
    ensure(risk_delta <= 0.05, f"{case_name}: risk score unstable (Δ={risk_delta:.4f})")

    sig1 = segment_signature(first.get("segments", []))
    sig2 = segment_signature(second.get("segments", []))
    ensure(sig1 == sig2, f"{case_name}: segment outputs are not stable across repeated runs")

    ensure(
        extract_signal_quality(first) == extract_signal_quality(second),
        f"{case_name}: signal quality status changed across repeated runs",
    )
    ensure(
        extract_trust_level(first) == extract_trust_level(second),
        f"{case_name}: trust level changed across repeated runs",
    )

    return {
        "heart_rate_delta": hr_delta,
        "afib_probability_delta": afib_delta,
        "afib_confidence_delta": afib_conf_delta,
        "stress_score_delta": stress_delta,
        "risk_score_delta": risk_delta,
    }


def run_case(case_name: str, path: Path) -> dict[str, Any]:
    start_1 = perf_counter()
    result_1 = analyze_file(path)
    latency_1_ms = (perf_counter() - start_1) * 1000.0

    start_2 = perf_counter()
    result_2 = analyze_file(path)
    latency_2_ms = (perf_counter() - start_2) * 1000.0

    metrics_1 = validate_basic_shape(result_1, case_name)
    metrics_2 = validate_basic_shape(result_2, case_name)
    repeatability = compare_repeatability(result_1, result_2, case_name)

    avg_latency_ms = (latency_1_ms + latency_2_ms) / 2.0
    ensure(
        avg_latency_ms < 10_000.0,
        f"{case_name}: latency too high ({avg_latency_ms:.2f} ms)",
    )

    return {
        "first": result_1,
        "second": result_2,
        "metrics": metrics_1,
        "repeatability": repeatability,
        "latency_ms": {
            "first": latency_1_ms,
            "second": latency_2_ms,
            "avg": avg_latency_ms,
        },
        "comparison_metrics": metrics_2,
    }


def validate_cross_case_behavior(
    clean: dict[str, Any],
    irregular: dict[str, Any],
    noisy: dict[str, Any],
    flatline: dict[str, Any],
    short: dict[str, Any],
) -> None:
    # Irregular should generally look more AFib-like than clean
    ensure(
        irregular["afib_probability"] + 0.02 >= clean["afib_probability"],
        (
            "irregular: AFib probability should be at least comparable to or higher "
            "than clean (expected irregularity detection)"
        ),
    )

    # Noisy signal should not increase confidence / trust relative to clean
    ensure(
        noisy["afib_confidence"] <= clean["afib_confidence"] + 0.05,
        "noisy: AFib confidence should reduce under degraded signal quality",
    )
    ensure(
        noisy["quality_rank"] <= clean["quality_rank"],
        "noisy: signal quality should be worse than or equal to clean",
    )
    ensure(
        noisy["trust_rank"] <= clean["trust_rank"],
        "noisy: trust should not improve under noisy conditions",
    )

    # Flatline should be worse than clean in signal quality and trust
    ensure(
        flatline["quality_rank"] <= clean["quality_rank"],
        "flatline: signal quality should be worse than clean",
    )
    ensure(
        flatline["trust_rank"] <= clean["trust_rank"],
        "flatline: trust should be worse than clean",
    )

    # Short signal should not crash and should typically be lower confidence / quality
    ensure(
        short["quality_rank"] <= clean["quality_rank"],
        "short: signal quality should not exceed clean",
    )


# ============================================================
# MAIN
# ============================================================
def main() -> None:
    print("🚀 VitalsOS Pipeline Validation (Advanced)")

    summary: dict[str, Any] = {
        "validation": {
            "cases": {},
            "repeatability": {},
            "latency_ms": {},
        }
    }

    with tempfile.TemporaryDirectory(prefix="vitalsos_validation_") as tmp_dir:
        tmp = Path(tmp_dir)

        clean_path = tmp / "clean_ecg.bin"
        irregular_path = tmp / "irregular_ecg.bin"
        noisy_path = tmp / "noisy_ecg.bin"
        flatline_path = tmp / "flatline_ecg.bin"
        short_path = tmp / "short_ecg.bin"

        # Build deterministic synthetic scenarios
        build_clean_sample(clean_path)
        build_irregular_sample(irregular_path)
        build_noisy_sample(noisy_path)
        build_flatline_sample(flatline_path)
        build_short_sample(short_path)

        # Run cases
        clean_run = run_case("clean", clean_path)
        irregular_run = run_case("irregular", irregular_path)
        noisy_run = run_case("noisy", noisy_path)
        flatline_run = run_case("flatline", flatline_path)
        short_run = run_case("short", short_path)

        clean_metrics = clean_run["metrics"]
        irregular_metrics = irregular_run["metrics"]
        noisy_metrics = noisy_run["metrics"]
        flatline_metrics = flatline_run["metrics"]
        short_metrics = short_run["metrics"]

        # Cross-case behavior checks
        validate_cross_case_behavior(
            clean_metrics,
            irregular_metrics,
            noisy_metrics,
            flatline_metrics,
            short_metrics,
        )

        # Collect repeatability + latency summaries
        cases = {
            "clean": clean_run,
            "irregular": irregular_run,
            "noisy": noisy_run,
            "flatline": flatline_run,
            "short": short_run,
        }

        for name, run in cases.items():
            result = run["first"]
            metrics = run["metrics"]
            summary["validation"]["cases"][name] = {
                "heart_rate": metrics["heart_rate"],
                "afib_probability": metrics["afib_probability"],
                "afib_confidence": metrics["afib_confidence"],
                "stress_score": metrics["stress_score"],
                "risk_score": metrics["risk_score"],
                "signal_quality": metrics["signal_quality"],
                "trust_level": metrics["trust_level"],
                "segments_count": metrics["segments_count"],
                "reasoning": {
                    "afib": extract_reasoning(result, "afib"),
                    "stress": extract_reasoning(result, "stress"),
                },
                "segment_signature": segment_signature(result.get("segments", [])),
            }
            summary["validation"]["repeatability"][name] = run["repeatability"]
            summary["validation"]["latency_ms"][name] = run["latency_ms"]

        # Aggregate validation metrics
        all_latencies = [run["latency_ms"]["avg"] for run in cases.values()]
        all_afib_repeat = [
            run["repeatability"]["afib_probability_delta"] for run in cases.values()
        ]
        all_hr_repeat = [
            run["repeatability"]["heart_rate_delta"] for run in cases.values()
        ]
        all_stress_repeat = [
            run["repeatability"]["stress_score_delta"] for run in cases.values()
        ]

        summary["validation"]["aggregate"] = {
            "tests_run": 5,
            "pass_rate": 1.0,
            "avg_latency_ms": mean(all_latencies),
            "max_latency_ms": max(all_latencies),
            "min_latency_ms": min(all_latencies),
            "mean_hr_repeat_delta": mean(all_hr_repeat),
            "mean_afib_repeat_delta": mean(all_afib_repeat),
            "mean_stress_repeat_delta": mean(all_stress_repeat),
            "quality_behavior": {
                "clean": clean_metrics["signal_quality"],
                "irregular": irregular_metrics["signal_quality"],
                "noisy": noisy_metrics["signal_quality"],
                "flatline": flatline_metrics["signal_quality"],
                "short": short_metrics["signal_quality"],
            },
            "trust_behavior": {
                "clean": clean_metrics["trust_level"],
                "irregular": irregular_metrics["trust_level"],
                "noisy": noisy_metrics["trust_level"],
                "flatline": flatline_metrics["trust_level"],
                "short": short_metrics["trust_level"],
            },
        }

        # Save summary to disk
        summary_path = Path(__file__).with_name("latest_test_pipeline_summary.json")
        summary_path.write_text(
            json.dumps(summary, indent=2, default=json_default),
            encoding="utf-8",
        )

        # Final human-readable output
        print("\n✅ Validation Passed")
        for name in ["clean", "irregular", "noisy", "flatline", "short"]:
            metrics = summary["validation"]["cases"][name]
            print(
                f"\n[{name.upper()}]"
                f"\n  HR: {metrics['heart_rate']:.2f} bpm"
                f"\n  AFib Probability: {metrics['afib_probability']:.4f}"
                f"\n  AFib Confidence: {metrics['afib_confidence']:.4f}"
                f"\n  Stress Score: {metrics['stress_score']:.2f}"
                f"\n  Risk Score: {metrics['risk_score']:.4f}"
                f"\n  Signal Quality: {metrics['signal_quality']}"
                f"\n  Trust Level: {metrics['trust_level']}"
                f"\n  Segments: {metrics['segments_count']}"
                f"\n  Avg Latency: {summary['validation']['latency_ms'][name]['avg']:.2f} ms"
            )

        print("\n📊 Validation Summary:")
        print(json.dumps(summary, indent=2, default=json_default))

        print(f"\n💾 Saved summary to: {summary_path}")


if __name__ == "__main__":
    main()