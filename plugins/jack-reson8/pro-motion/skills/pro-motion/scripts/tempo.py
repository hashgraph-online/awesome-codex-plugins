"""Refine one tempo hypothesis without mixing the phases of different instruments."""
import numpy as np


def refine(period, *tracks):
    """Return candidate seconds per beat and phase concentration, not a probability."""
    if not period or not np.isfinite(period) or period <= 0:
        return None, 0.0
    groups = [np.asarray(track, dtype=float) for track in tracks if len(track) >= 6]
    if not groups:
        return period, 0.0
    # Probe around the initial bin. Different instruments may land on different subdivisions.
    candidates = np.linspace(.94, 1.06, 481) / period
    scores = np.zeros(len(candidates))
    for times in groups:
        if len(times) > 2048:
            times = times[np.linspace(0, len(times)-1, 2048).astype(int)]
        phases = np.exp((2j * np.pi) * candidates[:, None] * (times-times[0]))
        scores += np.abs(phases.mean(axis=1)) / len(groups)
    peak = int(np.argmax(scores))
    if peak in (0, len(scores)-1) or scores[peak] < .55:
        return period, float(scores[len(scores)//2])
    return float(1 / candidates[peak]), float(scores[peak])
