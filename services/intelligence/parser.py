from __future__ import annotations

from pathlib import Path
from typing import Tuple

import numpy as np

RECORD_SIZE = 10


def parse_ecg_binary(file_path: str | Path) -> Tuple[np.ndarray, np.ndarray]:
    path = Path(file_path)
    payload = path.read_bytes()
    if not payload:
        raise ValueError("ECG file is empty")
    if len(payload) % RECORD_SIZE != 0:
        raise ValueError("ECG payload size must be divisible by 10 bytes")

    records = len(payload) // RECORD_SIZE
    ecg_values = np.empty(records, dtype=np.int16)
    timestamps = np.empty(records, dtype=np.int64)

    for idx in range(records):
        start = idx * RECORD_SIZE
        chunk = payload[start : start + RECORD_SIZE]
        ecg_values[idx] = int.from_bytes(chunk[:2], byteorder="little", signed=True)
        timestamps[idx] = int.from_bytes(chunk[2:], byteorder="little", signed=True)

    return ecg_values.astype(np.float64), timestamps
