"""Point, interval and per-regime metrics for quantile predictions.

Stage 1 reports on the VALIDATION partition only. The test partition stays
closed until Gate 4 (week 10).
"""

import numpy as np
import pandas as pd

from .config import QUANTILES

# (lower level, upper level) -> nominal coverage
INTERVALS = {"80": (0.10, 0.90), "90": (0.05, 0.95), "95": (0.025, 0.975)}


def pinball(y: np.ndarray, q: np.ndarray, alpha: float) -> float:
    diff = y - q
    return float(np.mean(np.maximum(alpha * diff, (alpha - 1) * diff)))


def metrics(y: np.ndarray, pred: np.ndarray, quantiles=QUANTILES) -> dict:
    qi = {round(a, 3): i for i, a in enumerate(quantiles)}
    out = {
        "n": int(len(y)),
        "mae_median": float(np.mean(np.abs(y - pred[:, qi[0.5]]))),
        "mean_pinball": float(np.mean([pinball(y, pred[:, i], a) for i, a in enumerate(quantiles)])),
    }
    for label, (lo, hi) in INTERVALS.items():
        lower, upper = pred[:, qi[lo]], pred[:, qi[hi]]
        out[f"coverage_{label}"] = float(np.mean((y >= lower) & (y <= upper)))
        out[f"width_{label}"] = float(np.mean(upper - lower))
    return out


def metrics_by_group(
    y: np.ndarray, pred: np.ndarray, groups: pd.Series, quantiles=QUANTILES
) -> pd.DataFrame:
    rows = [{"group": "ALL", **metrics(y, pred, quantiles)}]
    for name in sorted(groups.dropna().unique()):
        mask = (groups == name).to_numpy()
        rows.append({"group": str(name), **metrics(y[mask], pred[mask], quantiles)})
    return pd.DataFrame(rows)


def worst_group_coverage_error(table: pd.DataFrame, label: str = "90") -> float:
    """Largest |coverage - nominal| over the regimes (excludes the ALL row)."""
    nominal = int(label) / 100
    regimes = table[table["group"] != "ALL"]
    return float((regimes[f"coverage_{label}"] - nominal).abs().max())
