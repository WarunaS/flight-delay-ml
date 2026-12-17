"""Layer 3 (H4): does a calibrated probability make better decisions than a
fixed threshold on a point estimate?

A traveller can PROTECT a connection (rebook early, warn the hotel) at cost
c_protect, which avoids the cost of missing it, c_miss. Costs are normalised so
c_miss = 1 and c_protect = r (the cost ratio). The cost matrix is ASSUMED, so r
is swept (COST_RATIOS) and results are reported as a range. This is a decision
SIMULATION; there is no public ground truth of real recovery outcomes.

Policies:
  calibrated   protect when p > r           (minimises expected cost if p is calibrated)
  point        protect when the median predicted delay > slack T
  never        never protect
  always       always protect
"""

import numpy as np

from .config import COST_RATIOS


def realised_cost(protect: np.ndarray, missed: np.ndarray, ratio: float) -> float:
    return float(np.mean(np.where(protect, ratio, missed.astype(float))))


def simulate(
    p: np.ndarray, median_delay: np.ndarray, slack: np.ndarray, missed: np.ndarray, ratios=COST_RATIOS
) -> list[dict]:
    point_protect = median_delay > slack
    rows = []
    for r in ratios:
        calibrated = p > r
        rows.append(
            {
                "cost_ratio": r,
                "calibrated": realised_cost(calibrated, missed, r),
                "point": realised_cost(point_protect, missed, r),
                "never": realised_cost(np.zeros_like(missed, dtype=bool), missed, r),
                "always": r,
                "calibrated_protect_rate": float(calibrated.mean()),
                "calibrated_recall": float(calibrated[missed == 1].mean()) if missed.any() else float("nan"),
                "calibrated_false_alarm": float(calibrated[missed == 0].mean()) if (missed == 0).any() else float("nan"),
            }
        )
    return rows
