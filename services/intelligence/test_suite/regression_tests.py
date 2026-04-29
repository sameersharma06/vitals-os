from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import json
import statistics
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
DURATION_SECONDS = 24


def _write_binary(signal: np.ndarray, path: Path) -> None:
    with path.open('wb') as handle:
        for index, value in enumerate(signal):
            timestamp = index * int(1_000_000 / SAMPLE_RATE)
            handle.write(struct.pack('<hq', int(np.clip(value, -32768, 32767)), timestamp))


def run_regression_tests() -> List[Dict[str, Any]]:
    signal = nk.ecg_simulate(duration=DURATION_SECONDS, sampling_rate=SAMPLE_RATE, heart_rate=84, random_state=91) * 1200.0
    with tempfile.NamedTemporaryFile(suffix='.bin', delete=False) as temp:
        temp_path = Path(temp.name)
    _write_binary(signal, temp_path)
    try:
        results = [analyze_file(temp_path) for _ in range(10)]
    finally:
        temp_path.unlink(missing_ok=True)

    probs = [float(result['afib']['probability']) for result in results]
    labels = [tuple(segment['rhythm'] for segment in result['segments']) for result in results]
    variance = statistics.pvariance(probs) if len(probs) > 1 else 0.0
    passed = variance < 1e-6 and len(set(labels)) == 1
    return [{
        'name': 'repeatability_regression',
        'passed': passed,
        'outputs': {
            'probability_variance': variance,
            'segment_signature': list(labels[0]) if labels else [],
            'afib_probability': probs[0] if probs else 0.0,
        },
    }]


if __name__ == '__main__':
    print(json.dumps(run_regression_tests(), indent=2))
