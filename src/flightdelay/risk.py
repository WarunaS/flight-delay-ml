"""Layer 2: read connection risk off the calibrated delay distribution.

    p = P(arrival delay > T) = 1 - F(T),   T = scheduled connection gap - MCT

F is the piecewise-linear CDF through the calibrated quantiles. Beyond the
outermost quantiles it is held flat, so p never claims more certainty than the
calibration supports (the same rule the app's riskMath.ts uses).
"""

import numpy as np


def cdf_at(levels: np.ndarray, qvals: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Row-wise F(t). `qvals` is (n, k) sorted ascending, `levels` is (k,), `t` is (n,)."""
    levels = np.asarray(levels, dtype=float)
    qvals = np.asarray(qvals, dtype=float)
    t = np.asarray(t, dtype=float)
    n, k = qvals.shape
    above = (qvals < t[:, None]).sum(axis=1)  # number of quantiles strictly below t
    lo = np.clip(above - 1, 0, k - 1)
    hi = np.clip(above, 0, k - 1)
    rows = np.arange(n)
    q_lo, q_hi = qvals[rows, lo], qvals[rows, hi]
    span = np.where(q_hi > q_lo, q_hi - q_lo, 1.0)
    frac = np.where(q_hi > q_lo, (t - q_lo) / span, 1.0)
    F = levels[lo] + frac * (levels[hi] - levels[lo])
    F = np.where(above == 0, levels[0], F)
    return np.where(above == k, levels[-1], F)


def miss_probability(levels, qvals, slack_min) -> np.ndarray:
    return 1.0 - cdf_at(levels, qvals, slack_min)


def brier(p: np.ndarray, outcome: np.ndarray) -> float:
    return float(np.mean((p - outcome) ** 2))


def reliability(p: np.ndarray, outcome: np.ndarray, bins: int = 10) -> tuple[list[dict], float]:
    """Equal-width probability bins. Returns the curve and the expected calibration error."""
    edges = np.linspace(0, 1, bins + 1)
    which = np.clip(np.digitize(p, edges) - 1, 0, bins - 1)
    curve, ece = [], 0.0
    for b in range(bins):
        mask = which == b
        if not mask.any():
            continue
        mean_p, observed = float(p[mask].mean()), float(outcome[mask].mean())
        curve.append({"bin": f"{edges[b]:.1f}-{edges[b + 1]:.1f}", "n": int(mask.sum()), "mean_p": mean_p, "observed": observed})
        ece += mask.mean() * abs(mean_p - observed)
    return curve, float(ece)
