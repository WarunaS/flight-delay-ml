"""Bootstrap confidence intervals over DAYS, not flights (proposal §10).

Flights on one day share weather, congestion and aircraft, so they are not
independent. Resampling whole days keeps that dependence inside each replicate.
All methods are resampled with the SAME day indices, so differences between
methods (e.g. pooled minus Mondrian) get a paired interval.
"""

import numpy as np
import pandas as pd

from .config import BOOTSTRAP_REPLICATES, SEED


def _ci(values: np.ndarray) -> list[float]:
    return [float(np.nanpercentile(values, 2.5)), float(np.nanpercentile(values, 97.5))]


def bootstrap_interval_stats(
    dates: pd.Series,
    groups: pd.Series,
    y: np.ndarray,
    intervals: dict[str, tuple[np.ndarray, np.ndarray]],
    nominal: float,
    replicates: int = BOOTSTRAP_REPLICATES,
    seed: int = SEED,
    reference: str | None = None,
) -> dict:
    """`intervals`: method -> (lower, upper). Returns point estimates and 95% CIs for
    marginal coverage, worst-group coverage error and mean width, per method, plus
    worst-group error differences against `reference`."""
    day_codes, _ = pd.factorize(dates)
    group_codes, group_names = pd.factorize(groups.astype(str))
    D, R = day_codes.max() + 1, len(group_names)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, D, size=(replicates, D))

    per_method, wge_samples = {}, {}
    for method, (lower, upper) in intervals.items():
        covered = ((y >= lower) & (y <= upper)).astype(float)
        width = upper - lower
        cov = np.zeros((D, R))
        n = np.zeros((D, R))
        np.add.at(cov, (day_codes, group_codes), covered)
        np.add.at(n, (day_codes, group_codes), 1)
        w = np.bincount(day_codes, weights=width, minlength=D)
        nd = np.bincount(day_codes, minlength=D).astype(float)

        def stats(cov_s, n_s, w_s, nd_s):
            with np.errstate(invalid="ignore", divide="ignore"):
                rate = cov_s / n_s
            wge = np.nanmax(np.abs(rate - nominal), axis=-1)
            return cov_s.sum(-1) / n_s.sum(-1), wge, w_s / nd_s

        marg, wge, mean_w = stats(cov.sum(0), n.sum(0), w.sum(), nd.sum())
        b_marg, b_wge, b_w = stats(cov[idx].sum(1), n[idx].sum(1), w[idx].sum(1), nd[idx].sum(1))
        wge_samples[method] = b_wge
        with np.errstate(invalid="ignore", divide="ignore"):
            group_rate = cov.sum(0) / n.sum(0)
        per_method[method] = {
            "coverage": float(marg),
            "coverage_ci": _ci(b_marg),
            "worst_group_error": float(wge),
            "worst_group_error_ci": _ci(b_wge),
            "worst_group": str(group_names[int(np.nanargmax(np.abs(group_rate - nominal)))]),
            "mean_width": float(mean_w),
            "mean_width_ci": _ci(b_w),
        }

    if reference is not None:
        for method in per_method:
            if method != reference:
                diff = wge_samples[reference] - wge_samples[method]
                per_method[method]["wge_reduction_vs_" + reference] = float(
                    per_method[reference]["worst_group_error"] - per_method[method]["worst_group_error"]
                )
                per_method[method]["wge_reduction_ci"] = _ci(diff)
    return {"nominal": nominal, "days": int(D), "replicates": replicates, "methods": per_method}
