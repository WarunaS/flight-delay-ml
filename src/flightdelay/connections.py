"""Build connection pairs from BTS flights, with an observed outcome.

BTS has no passenger itineraries, so connections are constructed: an arriving
flight A and a departing flight B of the SAME carrier at the same airport, with
scheduled slack T = (B.sched_dep - A.sched_arr) - MCT in [0, MAX_SLACK_MIN].

Outcome ("timing failure", the label BTS supports, proposal §11): A's actual
arrival delay exceeds T, i.e. A lands too late to make B's scheduled departure.
That is exactly the event p = 1 - F(T) predicts, so the probabilities can be
tested with a reliability curve and Brier score.

MCT comes from data/reference/mct.csv where an airport is listed, otherwise the
declared DEFAULT_MCT_MIN (an assumption, swept in sensitivity analysis).
"""

import numpy as np
import pandas as pd

from .config import DEFAULT_MCT_MIN, MAX_SLACK_MIN, REFERENCE_DIR, SEED
from .features import TARGET


def load_mct(default_min: int = DEFAULT_MCT_MIN) -> tuple[dict[str, float], int]:
    path = REFERENCE_DIR / "mct.csv"
    table = {}
    if path.exists():
        df = pd.read_csv(path, comment="#")
        if len(df):
            table = dict(zip(df["airport"].astype(str), df["mct_min"].astype(float)))
    return table, default_min


def build_connections(
    flights: pd.DataFrame,
    mct_override: float | None = None,
    max_slack_min: int = MAX_SLACK_MIN,
    seed: int = SEED,
) -> pd.DataFrame:
    """One connection per arriving flight where a valid onward flight exists.

    `flights` must have a default RangeIndex (row positions are returned as
    `a_row` / `b_row`, used to look up predictions)."""
    mct_table, default_mct = load_mct()
    rng = np.random.default_rng(seed)
    minute = pd.Timedelta(minutes=1)
    out = []

    arrivals = flights.groupby(["dest", "carrier"], sort=False)
    departures = {k: g.sort_values("sched_dep") for k, g in flights.groupby(["origin", "carrier"], sort=False)}

    for (airport, carrier), arr in arrivals:
        dep = departures.get((airport, carrier))
        if dep is None:
            continue
        mct = mct_override if mct_override is not None else mct_table.get(airport, default_mct)
        dep_times = dep["sched_dep"].to_numpy()
        earliest = (arr["sched_arr"] + mct * minute).to_numpy()
        latest = (arr["sched_arr"] + (mct + max_slack_min) * minute).to_numpy()
        start = np.searchsorted(dep_times, earliest, side="left")
        stop = np.searchsorted(dep_times, latest, side="right")
        has = stop > start
        if not has.any():
            continue
        pick = start[has] + (rng.random(has.sum()) * (stop[has] - start[has])).astype(int)
        a = arr[has]
        b = dep.iloc[pick]
        gap = (b["sched_dep"].to_numpy() - a["sched_arr"].to_numpy()) / minute
        out.append(
            pd.DataFrame(
                {
                    "a_row": a.index.to_numpy(),
                    "b_row": b.index.to_numpy(),
                    "airport": airport,
                    "carrier": carrier,
                    "gap_min": gap,
                    "mct_min": mct,
                    "slack_min": gap - mct,
                    "a_regime": a["regime"].to_numpy(),
                    "flight_date": a["flight_date"].to_numpy(),
                    "missed": (a[TARGET].to_numpy() > gap - mct).astype(int),
                }
            )
        )
    if not out:
        return pd.DataFrame()
    return pd.concat(out, ignore_index=True)
