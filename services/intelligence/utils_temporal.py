from __future__ import annotations

import numpy as np


def smooth_probs(probs: np.ndarray | list[float], window: int = 3) -> np.ndarray:
    values = np.asarray(probs, dtype=float)
    if values.size == 0:
        return values
    if values.size < window:
        return values
    kernel = np.ones(window, dtype=float) / window
    return np.convolve(values, kernel, mode="same")
