"""Split conformal calibration of quantile predictions: pooled vs Mondrian.

Method: conformalized quantile regression (CQR; Romano, Patterson and Candès,
2019). For an interval (q_lo, q_hi) with miscoverage alpha, each calibration
flight scores

    s = max(q_lo - y, y - q_hi)        (> 0 when y falls outside the interval)

and the correction Q is the ceil((n + 1)(1 - alpha)) / n empirical quantile of
the scores. The calibrated interval is (q_lo - Q, q_hi + Q). Under
exchangeability this gives at least 1 - alpha coverage.

  pooled   one Q per interval, from all calibration flights (the baseline);
  mondrian one Q per interval AND per rotation regime (the contribution). Each
           regime then gets the guarantee on its own. Regimes with fewer than
           MIN_STRATUM_SIZE calibration flights fall back to pooled (reported).

Every symmetric pair of quantile levels is calibrated, so the result is still a
full set of quantiles: the calibrated distribution that Layer 2 reads risk from.
"""

import math

import numpy as np
import pandas as pd

from .config import MIN_STRATUM_SIZE, QUANTILES


def symmetric_pairs(quantiles=QUANTILES) -> list[tuple[int, int]]:
    """Index pairs (lo, hi) whose levels sum to 1, e.g. (0.05, 0.95)."""
    pairs = []
    for i, lo in enumerate(quantiles):
        for j, hi in enumerate(quantiles):
            if lo < 0.5 and math.isclose(lo + hi, 1.0):
                pairs.append((i, j))
    return pairs


def cqr_correction(scores: np.ndarray, alpha: float) -> float:
    n = len(scores)
    if n == 0:
        return float("nan")
    level = min(1.0, math.ceil((n + 1) * (1 - alpha)) / n)
    return float(np.quantile(scores, level, method="higher"))


class ConformalCalibrator:
    def __init__(self, mode: str, quantiles=QUANTILES, min_group_size: int = MIN_STRATUM_SIZE):
        if mode not in ("pooled", "mondrian"):
            raise ValueError(mode)
        self.mode = mode
        self.quantiles = tuple(quantiles)
        self.min_group_size = min_group_size
        self.pairs = symmetric_pairs(self.quantiles)
        self.pooled: dict[tuple[int, int], float] = {}
        self.by_group: dict[str, dict[tuple[int, int], float]] = {}
        self.group_sizes: dict[str, int] = {}
        self.fallback_groups: list[str] = []

    def _corrections(self, pred: np.ndarray, y: np.ndarray) -> dict[tuple[int, int], float]:
        out = {}
        for lo, hi in self.pairs:
            alpha = 1 - (self.quantiles[hi] - self.quantiles[lo])
            scores = np.maximum(pred[:, lo] - y, y - pred[:, hi])
            out[(lo, hi)] = cqr_correction(scores, alpha)
        return out

    def fit(self, pred: np.ndarray, y: np.ndarray, groups: pd.Series | None = None) -> "ConformalCalibrator":
        self.pooled = self._corrections(pred, y)
        if self.mode == "mondrian":
            if groups is None:
                raise ValueError("mondrian calibration needs group labels")
            labels = np.asarray(groups.astype(str))
            for g in sorted(set(labels)):
                mask = labels == g
                self.group_sizes[g] = int(mask.sum())
                if mask.sum() >= self.min_group_size:
                    self.by_group[g] = self._corrections(pred[mask], y[mask])
                else:
                    self.fallback_groups.append(g)
        return self

    def transform(self, pred: np.ndarray, groups: pd.Series | None = None) -> np.ndarray:
        out = pred.astype(float).copy()
        labels = None if groups is None else np.asarray(groups.astype(str))
        for pair in self.pairs:
            lo, hi = pair
            correction = np.full(len(out), self.pooled[pair])
            if self.mode == "mondrian" and labels is not None:
                for g, table in self.by_group.items():
                    correction[labels == g] = table[pair]
            out[:, lo] -= correction
            out[:, hi] += correction
        return np.sort(out, axis=1)

    def to_dict(self) -> dict:
        def table(t):
            return {f"{self.quantiles[lo]}-{self.quantiles[hi]}": v for (lo, hi), v in t.items()}

        return {
            "mode": self.mode,
            "min_group_size": self.min_group_size,
            "pooled": table(self.pooled),
            "by_group": {g: table(t) for g, t in self.by_group.items()},
            "group_sizes": self.group_sizes,
            "fallback_groups": self.fallback_groups,
        }
