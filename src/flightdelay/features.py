"""Pre-departure features, computed as of the prediction time.

Prediction time = scheduled departure - PREDICTION_HORIZON_MIN.

The inbound aircraft's final arrival delay is only known if it has landed by
then, and with typical 30-60 min turnarounds it usually has not. So the model
sees what an observer would see at that moment, step by step: the inbound's
departure delay once it has taken off; otherwise a lower bound ("not departed
yet, so at least N min late"). Those lower bounds are real-time information, not
leakage.

Columns that describe what happened AFTER the prediction time (the flight's own
delays, the inbound's final delay when it lands later) stay in the frame for
evaluation, but are never listed in FEATURES_*. tests/test_features.py checks this.
"""

import numpy as np
import pandas as pd

from .config import LATE_INBOUND_MIN, PREDICTION_HORIZON_MIN, TIGHT_SLACK_MIN

TARGET = "arr_delay_min"

CATEGORICAL = ["carrier", "origin", "dest", "route"]

FEATURES_BASE = [
    "carrier",
    "origin",
    "dest",
    "route",
    "month",
    "day_of_week",
    "dep_hour",
    "arr_hour",
    "distance_mi",
    "crs_elapsed_min",
    "origin_hour_departures",
    "dest_hour_arrivals",
]

FEATURES_ROTATION = [
    "has_inbound_f",
    "rotation_depth_f",
    "sched_turnaround_min",
    "inbound_departed",
    "inbound_landed",
    "inbound_dep_delay_obs",
    "inbound_delay_obs",
    "turnaround_slack_obs",
]

FEATURES_ALL = FEATURES_BASE + FEATURES_ROTATION

# Known only after the prediction time. Must never be a feature.
FORBIDDEN = [
    "arr_delay_min",
    "dep_delay_min",
    "inbound_dep_delay_min",
    "inbound_arr_delay_min",
    "turnaround_slack_min",
    "status",
    "cancelled",
    "diverted",
]

REGIMES = ["first_leg", "inbound_on_time", "inbound_late_slack", "inbound_late_tight"]


def add_features(flights: pd.DataFrame, horizon_min: int = PREDICTION_HORIZON_MIN) -> pd.DataFrame:
    """`flights` must have rotation columns (rotation.build_rotations)."""
    df = flights.copy()
    minute = pd.Timedelta(minutes=1)

    df["month"] = df["sched_dep"].dt.month
    df["day_of_week"] = df["sched_dep"].dt.day_of_week
    df["dep_hour"] = df["sched_dep"].dt.hour
    df["arr_hour"] = df["sched_arr"].dt.hour
    df["route"] = df["origin"] + "-" + df["dest"]

    # Scheduled traffic is published in advance, so counting it is leak-free.
    dep_slot = df["sched_dep"].dt.floor("h")
    arr_slot = df["sched_arr"].dt.floor("h")
    df["origin_hour_departures"] = df.groupby([df["origin"], dep_slot])["flight_id"].transform("size")
    df["dest_hour_arrivals"] = df.groupby([df["dest"], arr_slot])["flight_id"].transform("size")

    has_inbound = df["has_inbound"].fillna(False).astype(bool)
    prediction_time = df["sched_dep"] - horizon_min * minute
    inbound_sched_dep = pd.to_datetime(df["inbound_sched_dep"])
    inbound_sched_arr = df["sched_dep"] - pd.to_timedelta(df["sched_turnaround_min"], unit="min")
    inbound_actual_dep = inbound_sched_dep + pd.to_timedelta(df["inbound_dep_delay_min"], unit="min")
    inbound_actual_arr = inbound_sched_arr + pd.to_timedelta(df["inbound_arr_delay_min"], unit="min")

    # What an observer knows at prediction time, step by step through the inbound leg.
    departed = has_inbound & inbound_actual_dep.notna() & (inbound_actual_dep <= prediction_time)
    landed = has_inbound & inbound_actual_arr.notna() & (inbound_actual_arr <= prediction_time)
    # Not departed / not landed yet: it is at least this many minutes late.
    dep_lower = ((prediction_time - inbound_sched_dep) / minute).clip(lower=0)
    arr_lower = ((prediction_time - inbound_sched_arr) / minute).clip(lower=0)

    dep_delay_obs = np.where(departed, df["inbound_dep_delay_min"], dep_lower)
    # Best available estimate of the inbound arrival delay:
    #   landed   -> its actual arrival delay
    #   departed -> its departure delay (a delay usually carries through the flight)
    #   neither  -> the lower bound on how late it already is
    delay_obs = np.where(
        landed,
        df["inbound_arr_delay_min"],
        np.maximum(dep_delay_obs, arr_lower),
    )

    df["has_inbound_f"] = has_inbound.astype(int)
    df["rotation_depth_f"] = df["rotation_depth"].astype("float")
    df["inbound_departed"] = np.where(has_inbound, departed.astype(int), np.nan)
    df["inbound_landed"] = np.where(has_inbound, landed.astype(int), np.nan)
    df["inbound_dep_delay_obs"] = np.where(has_inbound, dep_delay_obs, np.nan)
    df["inbound_delay_obs"] = np.where(has_inbound, delay_obs, np.nan)
    df["turnaround_slack_obs"] = df["sched_turnaround_min"] - df["inbound_delay_obs"]

    df["regime"] = assign_regime(df)
    return df


def assign_regime(df: pd.DataFrame) -> pd.Series:
    has_inbound = df["has_inbound_f"] == 1
    late = df["inbound_delay_obs"] >= LATE_INBOUND_MIN
    tight = df["turnaround_slack_obs"] < TIGHT_SLACK_MIN
    regime = np.select(
        [~has_inbound, has_inbound & ~late, has_inbound & late & ~tight, has_inbound & late & tight],
        REGIMES,
        default="first_leg",
    )
    return pd.Series(regime, index=df.index, dtype="string")
