from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import json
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
DURATION_SECONDS = 22
BASE_SIGNAL = nk.ecg_simulate(duration=DURATION_SECONDS, sampling_rate=SAMPLE_RATE, heart_rate=78, random_state=42) * 1200.0


def _write_binary(signal: np.ndarray, path: Path, sample_rate: int = SAMPLE_RATE) -> None:
    with path.open('wb') as handle:
        for index, value in enumerate(signal):
            timestamp = index * int(1_000_000 / sample_rate)
            handle.write(struct.pack('<hq', int(np.clip(value, -32768, 32767)), timestamp))


def _run_variant(name: str, signal: np.ndarray) -> Dict[str, Any]:
    with tempfile.NamedTemporaryFile(suffix='.bin', delete=False) as temp:
        temp_path = Path(temp.name)
    _write_binary(signal, temp_path)
    try:
        result = analyze_file(temp_path)
    finally:
        temp_path.unlink(missing_ok=True)
    passed = result['signal_quality']['status'] in {'good', 'noisy', 'bad'} and result['afib']['confidence'] <= 1.0
    return {
        'name': name,
        'passed': bool(passed),
        'outputs': {
            'quality': result['signal_quality']['status'],
            'quality_confidence': result['signal_quality']['confidence'],
            'afib_confidence': result['afib']['confidence'],
            'afib_probability': result['afib']['probability'],
        },
    }


def run_noise_tests() -> List[Dict[str, Any]]:
    rng = np.random.default_rng(7)
    gaussian = BASE_SIGNAL + rng.normal(0, 400, len(BASE_SIGNAL))
    drift = BASE_SIGNAL + 300 * np.sin(np.linspace(0, 8 * np.pi, len(BASE_SIGNAL)))
    dropout = BASE_SIGNAL.copy()
    dropout[1200:1800] = 0
    spikes = BASE_SIGNAL.copy()
    spike_indices = rng.integers(0, len(spikes), size=40)
    spikes[spike_indices] += rng.normal(2500, 600, len(spike_indices))
    return [
        _run_variant('gaussian_noise', gaussian),
        _run_variant('baseline_drift', drift),
        _run_variant('signal_dropout', dropout),
        _run_variant('spike_artifacts', spikes),
    ]


if __name__ == '__main__':
    print(json.dumps(run_noise_tests(), indent=2))
