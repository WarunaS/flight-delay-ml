"""Rebuild aircraft rotations by chaining legs flown by the same tail number.

A leg is linked to its inbound leg (the previous leg of the same aircraft) when:
  * the inbound leg arrived where this leg departs (continuity), and
  * the scheduled ground time between them is within
    [MIN_TURNAROUND_MIN, MAX_TURNAROUND_MIN] (same rotation, not an overnight stop).

Both times compared are local clock times at the same airport, so the
turnaround needs no time-zone conversion.

Cancelled legs never move the aircraft, so they are left out of the chain and
get no rotation features (they form their own regime downstream).

LEAKAGE NOTE: `inbound_arr_delay_min` is the inbound leg's *final* arrival delay.
It is only known at prediction time if the inbound aircraft has already landed.
Which features may be used, and at what prediction timestamp, is settled in the
week-4 leakage audit (Gate 3), not here. This module only reconstructs the chain.
"""

import pandas as pd

from .config import MAX_TURNAROUND_MIN, MIN_TURNAROUND_MIN

ROTATION_COLUMNS = [
    "has_inbound",
    "rotation_depth",
    "inbound_flight_id",
    "inbound_status",
    "inbound_sched_dep",
    "inbound_dep_delay_min",
    "inbound_arr_delay_min",
    "sched_turnaround_min",
    "turnaround_slack_min",
    "chk_pair_in_window",
    "chk_pair_continuous",
]


def build_rotations(
    flights: pd.DataFrame,
    min_turnaround_min: int = MIN_TURNAROUND_MIN,
    max_turnaround_min: int = MAX_TURNAROUND_MIN,
) -> pd.DataFrame:
    """Return `flights` with rotation columns added (NaN where they do not apply)."""
    out = flights.drop(columns=ROTATION_COLUMNS, errors="ignore").copy()

    chainable = ~out["cancelled"] & out["tail_number"].notna()
    legs = out.loc[chainable].sort_values(["tail_number", "sched_dep", "flight_id"])
    by_tail = legs.groupby("tail_number", sort=False)
    prev = by_tail[
        ["dest", "sched_dep", "sched_arr", "dep_delay_min", "arr_delay_min", "flight_id", "status"]
    ].shift(1)

    gap_min = (legs["sched_dep"] - prev["sched_arr"]) / pd.Timedelta(minutes=1)
    has_prev = prev["flight_id"].notna()
    in_window = gap_min.between(min_turnaround_min, max_turnaround_min)
    continuous = prev["dest"] == legs["origin"]
    linked = (in_window & continuous.fillna(False)).astype(bool)

    # Each unlinked leg starts a new rotation; depth counts legs within it.
    rotation_id = (~linked).groupby(legs["tail_number"]).cumsum()
    depth = legs.groupby([legs["tail_number"], rotation_id]).cumcount() + 1

    inbound_delay = prev["arr_delay_min"].where(linked)
    turnaround = gap_min.where(linked)

    features = pd.DataFrame(
        {
            "has_inbound": linked,
            "rotation_depth": depth,
            "inbound_flight_id": prev["flight_id"].where(linked),
            "inbound_status": prev["status"].where(linked),
            "inbound_sched_dep": prev["sched_dep"].where(linked),
            "inbound_dep_delay_min": prev["dep_delay_min"].where(linked),
            "inbound_arr_delay_min": inbound_delay,
            "sched_turnaround_min": turnaround,
            # Negative slack: the inbound delay is larger than the planned ground time.
            "turnaround_slack_min": turnaround - inbound_delay,
            # Diagnostics for the Gate 1 report: only defined when a previous
            # leg of the same tail exists in the data.
            "chk_pair_in_window": in_window.where(has_prev),
            "chk_pair_continuous": continuous.where(has_prev),
        },
        index=legs.index,
    )
    out = out.join(features)
    out["has_inbound"] = out["has_inbound"].astype("boolean")
    out["rotation_depth"] = out["rotation_depth"].astype("Int64")
    return out
