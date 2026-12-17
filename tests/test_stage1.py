import numpy as np
import pandas as pd
import pytest

from flightdelay.config import QUANTILES
from flightdelay.dataset import build_from_raw
from flightdelay.evaluate import metrics, pinball
from flightdelay.features import FEATURES_ALL, FORBIDDEN, add_features
from flightdelay.ingest import normalise
from flightdelay.models import LGBMQuantileModel, NaiveQuantileBaseline
from flightdelay.rotation import build_rotations
from flightdelay.split import assign_partitions
from flightdelay.synthetic import make_raw

from test_pipeline import leg


def featurise(rows):
    return add_features(build_rotations(normalise(pd.DataFrame(rows)))).set_index("flight_number")


# ---- leakage ---------------------------------------------------------------


def test_no_forbidden_column_is_a_feature():
    assert not set(FORBIDDEN) & set(FEATURES_ALL)


def test_inbound_not_departed_uses_a_lower_bound_not_the_future():
    # Inbound scheduled 08:00, departs 150 min late (10:30). Target departs 10:00,
    # predicted at 09:00: the inbound has not left yet, so the model may only know
    # "at least 60 min late", never the final 150.
    rows = [
        leg("N1", 1, "AAA", "BBB", "0800", "0900", 60, arr_delay=150),
        leg("N1", 2, "BBB", "CCC", "1000", "1100", 60),
    ]
    rows[0]["DepDelay"] = "150"  # the true delay is in the data...
    target = featurise(rows).loc["2"]
    assert target["inbound_departed"] == 0
    assert target["inbound_dep_delay_obs"] == 60  # ...but only the lower bound is a feature
    assert target["inbound_delay_obs"] == 60


def test_inbound_departed_late_is_seen():
    rows = [
        leg("N1", 1, "AAA", "BBB", "0600", "0700", 60, arr_delay=40),
        leg("N1", 2, "BBB", "CCC", "0800", "0900", 60),
    ]
    rows[0]["DepDelay"] = "35"  # left 06:35, before the 07:00 prediction time
    target = featurise(rows).loc["2"]
    assert target["inbound_departed"] == 1
    assert target["inbound_landed"] == 0  # lands 07:40, after prediction time
    assert target["inbound_delay_obs"] == 35
    assert target["regime"] == "inbound_late_tight"  # 60-min turn - 35 = 25 < 30


def test_first_leg_has_no_inbound_features():
    flights = featurise([leg("N1", 1, "AAA", "BBB", "0600", "0700", 60)])
    assert flights.loc["1", "regime"] == "first_leg"
    assert np.isnan(flights.loc["1", "inbound_delay_obs"])


# ---- split -----------------------------------------------------------------


def test_split_is_chronological_and_by_whole_days():
    data, _ = build_from_raw(make_raw(n_days=40, n_tails=20, seed=1))
    data["partition"] = assign_partitions(data)
    order = ["train", "calib", "valid", "test"]
    last_day = None
    for name in order:
        days = data.loc[data["partition"] == name, "flight_date"]
        assert len(days)
        if last_day is not None:
            assert days.min() > last_day
        last_day = days.max()
    assert data.groupby("flight_date")["partition"].nunique().max() == 1


# ---- models and metrics -----------------------------------------------------


def test_pinball_and_coverage():
    y = np.array([0.0, 10.0])
    assert pinball(y, np.array([5.0, 5.0]), 0.5) == pytest.approx(2.5)
    pred = np.tile([-7, -5, -3, -1, 0, 1, 3, 5, 7], (2, 1)).astype(float)
    assert metrics(y, pred)["coverage_90"] == 0.5


def test_models_train_and_return_sorted_quantiles():
    data, _ = build_from_raw(make_raw(n_days=30, n_tails=60, seed=2))
    data["partition"] = assign_partitions(data)
    train, valid = data[data["partition"] == "train"], data[data["partition"] == "valid"]

    for model in (NaiveQuantileBaseline().fit(train), LGBMQuantileModel("t", FEATURES_ALL, num_boost_round=50).fit(train, valid)):
        pred = model.predict(valid)
        assert pred.shape == (len(valid), len(QUANTILES))
        assert np.all(np.diff(pred, axis=1) >= 0)
        assert not np.isnan(pred).any()
