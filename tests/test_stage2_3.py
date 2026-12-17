import numpy as np
import pandas as pd
import pytest

from flightdelay.conformal import ConformalCalibrator, cqr_correction, symmetric_pairs
from flightdelay.connections import build_connections
from flightdelay.dataset import build_from_raw
from flightdelay.decision import realised_cost, simulate
from flightdelay.risk import brier, cdf_at, miss_probability, reliability
from flightdelay.synthetic import make_raw
from flightdelay.uncertainty import bootstrap_interval_stats

LEVELS = (0.025, 0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.975)


def heteroscedastic(n, seed):
    """Two groups; group B is 3x noisier. A model that ignores the groups predicts
    the same quantiles for both, so pooled calibration under-covers B."""
    rng = np.random.default_rng(seed)
    group = np.where(rng.random(n) < 0.3, "B", "A")
    y = rng.normal(0, np.where(group == "B", 30, 10))
    from scipy.stats import norm  # noqa: PLC0415 - test-only dependency of scikit/scipy

    pred = np.tile(norm.ppf(LEVELS, scale=15), (n, 1))
    return pred, y, pd.Series(group)


# ---- conformal ---------------------------------------------------------------


def test_symmetric_pairs():
    assert [(LEVELS[a], LEVELS[b]) for a, b in symmetric_pairs(LEVELS)] == [
        (0.025, 0.975),
        (0.05, 0.95),
        (0.10, 0.90),
        (0.25, 0.75),
    ]


def test_cqr_correction_uses_finite_sample_quantile():
    scores = np.arange(1, 10, dtype=float)  # n = 9, alpha = 0.1 -> ceil(10 * 0.9) / 9 = 1.0
    assert cqr_correction(scores, 0.1) == 9


def test_pooled_meets_marginal_coverage_but_mondrian_fixes_the_noisy_group():
    pred_c, y_c, g_c = heteroscedastic(20_000, seed=1)
    pred_t, y_t, g_t = heteroscedastic(20_000, seed=2)
    lo, hi = LEVELS.index(0.05), LEVELS.index(0.95)

    pooled = ConformalCalibrator("pooled", LEVELS).fit(pred_c, y_c).transform(pred_t)
    mondrian = ConformalCalibrator("mondrian", LEVELS).fit(pred_c, y_c, g_c).transform(pred_t, g_t)

    def cover(p, mask=slice(None)):
        return np.mean((y_t[mask] >= p[mask, lo]) & (y_t[mask] <= p[mask, hi]))

    b = (g_t == "B").to_numpy()
    assert cover(pooled) == pytest.approx(0.90, abs=0.01)  # marginal guarantee holds
    assert cover(pooled, b) < 0.85  # ...while the noisy group is under-covered (H2 shape)
    assert cover(mondrian, b) == pytest.approx(0.90, abs=0.015)  # Mondrian fixes it (H3 shape)
    assert cover(mondrian, ~b) == pytest.approx(0.90, abs=0.015)


def test_small_groups_fall_back_to_pooled():
    pred, y, groups = heteroscedastic(1_000, seed=3)
    groups.iloc[:50] = "TINY"
    cal = ConformalCalibrator("mondrian", LEVELS, min_group_size=200).fit(pred, y, groups)
    assert "TINY" in cal.fallback_groups and "TINY" not in cal.by_group


# ---- risk ----------------------------------------------------------------------


def test_cdf_matches_interpolation_and_is_flat_outside():
    q = np.array([[-10.0, 0, 10, 20, 30, 40, 50, 60, 70]])
    for t in (-5.0, 12.0, 33.0, 69.0):
        assert cdf_at(LEVELS, q, np.array([t]))[0] == pytest.approx(np.interp(t, q[0], LEVELS))
    assert cdf_at(LEVELS, q, np.array([-100.0]))[0] == 0.025
    assert miss_probability(LEVELS, q, np.array([500.0]))[0] == pytest.approx(0.025)


def test_brier_and_reliability():
    p, o = np.array([0.0, 1.0, 0.5, 0.5]), np.array([0, 1, 1, 0])
    assert brier(p, o) == pytest.approx(0.125)
    curve, ece = reliability(p, o)
    assert ece == pytest.approx(0.0)
    assert sum(r["n"] for r in curve) == 4


# ---- connections ---------------------------------------------------------------


def test_connections_are_same_carrier_with_slack_in_range_and_correct_outcome():
    data, _ = build_from_raw(make_raw(n_days=5, n_tails=60, seed=4))
    conn = build_connections(data, mct_override=45)
    assert len(conn)
    a, b = data.loc[conn["a_row"]], data.loc[conn["b_row"]]
    assert (a["dest"].to_numpy() == b["origin"].to_numpy()).all()
    assert (a["carrier"].to_numpy() == b["carrier"].to_numpy()).all()
    assert conn["slack_min"].between(0, 120).all()
    assert (conn["missed"] == (a["arr_delay_min"].to_numpy() > conn["slack_min"].to_numpy())).all()


# ---- decisions -------------------------------------------------------------------


def test_realised_cost_and_policies():
    missed = np.array([1, 0, 0, 1])
    assert realised_cost(np.array([True, False, False, False]), missed, 0.3) == pytest.approx((0.3 + 0 + 0 + 1) / 4)
    rows = simulate(np.array([0.9, 0.1, 0.1, 0.6]), np.zeros(4), np.ones(4), missed, ratios=(0.5,))
    assert rows[0]["calibrated"] == pytest.approx(0.5 / 2 + 0)  # protects exactly the two misses
    assert rows[0]["never"] == 0.5


# ---- bootstrap -------------------------------------------------------------------


def test_bootstrap_by_day_returns_cis_and_paired_reduction():
    rng = np.random.default_rng(5)
    n = 3_000
    dates = pd.Series(rng.integers(0, 30, n))
    groups = pd.Series(np.where(rng.random(n) < 0.5, "A", "B"))
    y = rng.normal(size=n)
    wide = (np.full(n, -1.645), np.full(n, 1.645))
    narrow = (np.full(n, -0.5), np.full(n, 0.5))
    out = bootstrap_interval_stats(dates, groups, y, {"pooled": narrow, "good": wide}, 0.90, replicates=200, reference="pooled")
    good = out["methods"]["good"]
    assert good["coverage_ci"][0] < good["coverage"] < good["coverage_ci"][1]
    assert good["wge_reduction_ci"][0] > 0  # clearly better than the narrow interval
