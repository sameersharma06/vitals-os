from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import json
import struct
import tempfile
import time
from typing import Any, Dict, List

import neurokit2 as nk
import numpy as np

try:
    from services.intelligence.pipeline import analyze_file
except ImportError:  # pragma: no cover
    from ..pipeline import analyze_file


SAMPLE_RATE = 250


def _write_binary(signal: np.ndarray, path: Path) -> None:
    with path.open('wb') as handle:
        for index, value in enumerate(signal):
            timestamp = index * int(1_000_000 / SAMPLE_RATE)
            handle.write(struct.pack('<hq', int(np.clip(value, -32768, 32767)), timestamp))


def _run_perf_case(name: str, samples: int) -> Dict[str, Any]:
    duration = samples / SAMPLE_RATE
    signal = nk.ecg_simulate(duration=duration, sampling_rate=SAMPLE_RATE, heart_rate=82, random_state=samples) * 1200.0
    with tempfile.NamedTemporaryFile(suffix='.bin', delete=False) as temp:
        temp_path = Path(temp.name)
    _write_binary(signal, temp_path)
    started = time.perf_counter()
    try:
        result = analyze_file(temp_path)
    finally:
        elapsed = time.perf_counter() - started
        temp_path.unlink(missing_ok=True)
    passed = elapsed < 3.0 and result['samples']['count'] == samples
    return {
        'name': name,
        'passed': passed,
        'outputs': {
            'elapsed_seconds': round(elapsed, 4),
            'samples': samples,
            'heart_rate': result['heart_rate'],
        },
    }


def run_performance_tests() -> List[Dict[str, Any]]:
    return [
        _run_perf_case('perf_10k_samples', 10_000),
        _run_perf_case('perf_50k_samples', 50_000),
    ]


if __name__ == '__main__':
    print(json.dumps(run_performance_tests(), indent=2))
