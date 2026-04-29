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

import numpy as np

try:
    from services.intelligence.pipeline import analyze_file
except ImportError:  # pragma: no cover
    from ..pipeline import analyze_file


SAMPLE_RATE = 250


def _write_binary(signal: np.ndarray, path: Path, sample_rate: int = SAMPLE_RATE) -> None:
    with path.open('wb') as handle:
        for index, value in enumerate(signal):
            timestamp = index * int(1_000_000 / sample_rate)
            handle.write(struct.pack('<hq', int(np.clip(value, -32768, 32767)), timestamp))


def _run_signal_case(name: str, signal: np.ndarray, expect_quality: str | None = None) -> Dict[str, Any]:
    with tempfile.NamedTemporaryFile(suffix='.bin', delete=False) as temp:
        temp_path = Path(temp.name)
    _write_binary(signal, temp_path)
    try:
        result = analyze_file(temp_path)
        passed = not _contains_nan(result)
        if expect_quality is not None:
            passed = passed and result['signal_quality']['status'] == expect_quality
        outputs = {
            'heart_rate': result['heart_rate'],
            'quality': result['signal_quality']['status'],
            'segments': len(result['segments']),
        }
    except Exception as exc:  # pragma: no cover
        passed = False
        outputs = {'error': str(exc)}
    finally:
        temp_path.unlink(missing_ok=True)
    return {'name': name, 'passed': passed, 'outputs': outputs}


def _contains_nan(value: Any) -> bool:
    if isinstance(value, dict):
        return any(_contains_nan(item) for item in value.values())
    if isinstance(value, list):
        return any(_contains_nan(item) for item in value)
    if isinstance(value, float):
        return bool(np.isnan(value))
    return False


def run_edge_case_tests() -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []

    with tempfile.NamedTemporaryFile(suffix='.bin', delete=False) as temp:
        empty_path = Path(temp.name)
    try:
        analyze_file(empty_path)
        results.append({'name': 'empty_signal', 'passed': False, 'outputs': {'error': 'expected failure'}})
    except Exception as exc:
        results.append({'name': 'empty_signal', 'passed': 'empty' in str(exc).lower(), 'outputs': {'error': str(exc)}})
    finally:
        empty_path.unlink(missing_ok=True)

    short_signal = 1200 * np.sin(np.linspace(0, 6 * math.pi, SAMPLE_RATE * 2))
    results.append(_run_signal_case('very_short_signal', short_signal))

    flatline = np.zeros(SAMPLE_RATE * 8)
    results.append(_run_signal_case('flatline_signal', flatline, expect_quality='bad'))

    constant_rr = 800 * np.sin(np.linspace(0, 18 * math.pi, SAMPLE_RATE * 12))
    results.append(_run_signal_case('constant_rr_intervals', constant_rr))

    sudden_change = np.concatenate([
        1000 * np.sin(np.linspace(0, 14 * math.pi, SAMPLE_RATE * 8)),
        1000 * np.sin(np.linspace(0, 22 * math.pi, SAMPLE_RATE * 8)),
    ])
    results.append(_run_signal_case('sudden_rhythm_change', sudden_change))
    return results


if __name__ == '__main__':
    print(json.dumps(run_edge_case_tests(), indent=2))
