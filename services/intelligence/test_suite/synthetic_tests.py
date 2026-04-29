from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import json
import math
import struct
import tempfile
from typing import Any, Dict, List

import neurokit2 as nk
import numpy as np

try:
    from services.intelligence.pipeline import analyze_file
except ImportError:  # pragma: no cover
    from ..pipeline import analyze_file


SAMPLE_RATE = 250
DURATION_SECONDS = 20


def _write_binary(signal: np.ndarray, path: Path, sample_rate: int = SAMPLE_RATE) -> None:
    with path.open("wb") as handle:
        for index, value in enumerate(signal):
            timestamp = index * int(1_000_000 / sample_rate)
            handle.write(struct.pack("<hq", int(np.clip(value, -32768, 32767)), timestamp))


def _run_case(name: str, heart_rate: int, expected_min: float, expected_max: float) -> Dict[str, Any]:
    signal = nk.ecg_simulate(duration=DURATION_SECONDS, sampling_rate=SAMPLE_RATE, heart_rate=heart_rate, random_state=heart_rate)
    scaled = signal * 1200.0
    with tempfile.NamedTemporaryFile(suffix='.bin', delete=False) as temp:
        temp_path = Path(temp.name)
    _write_binary(scaled, temp_path)
    try:
        result = analyze_file(temp_path)
    finally:
        temp_path.unlink(missing_ok=True)

    measured_hr = float(result['heart_rate'])
    afib_prob = float(result['afib']['probability'])
    stress_score = float(result['stress']['score'])
    passed = expected_min <= measured_hr <= expected_max and afib_prob < 55.0 and 0.0 <= stress_score <= 100.0
    return {
        'name': name,
        'passed': passed,
        'outputs': {
            'heart_rate': measured_hr,
            'afib_probability': afib_prob,
            'stress_score': stress_score,
            'quality': result['signal_quality']['status'],
        },
    }


def run_synthetic_tests() -> List[Dict[str, Any]]:
    return [
        _run_case('synthetic_normal_ecg', 72, 66.0, 78.0),
        _run_case('synthetic_tachycardia_ecg', 118, 108.0, 128.0),
        _run_case('synthetic_bradycardia_ecg', 48, 42.0, 58.0),
    ]


if __name__ == '__main__':
    print(json.dumps(run_synthetic_tests(), indent=2))
