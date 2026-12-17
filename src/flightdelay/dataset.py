"""Build the modelling table from raw BTS months.

Order matters:
  1. rotations are built on ALL flights (aircraft fly through small airports too);
  2. features are added (congestion counts also use all flights);
  3. only flights between the TOP_N busiest airports are kept;
  4. only completed flights form the regression set. Cancelled and diverted
     flights are counted and reported as their own regime, never imputed.

Months are processed one at a time so 18-24 months fit in a laptop's memory.
The last day of the previous month is carried in, so rotations that cross
midnight at a month boundary are not cut.
"""

from pathlib import Path

import pandas as pd

from .config import TOP_N_AIRPORTS
from .features import FEATURES_ALL, TARGET, add_features
from .ingest import normalise, read_month_raw
from .rotation import build_rotations

KEEP = list(
    dict.fromkeys(
        [
            "flight_date",
            "flight_id",
            "carrier",
            "flight_number",
            "origin",
            "dest",
            "sched_dep",
            "sched_arr",
            "regime",
            "inbound_flight_id",
            TARGET,
            *FEATURES_ALL,
        ]
    )
)


def top_airports(origins: pd.Series, n: int) -> list[str]:
    return origins.value_counts().head(n).index.tolist()


def _model_rows(flights: pd.DataFrame, airports: list[str]) -> tuple[pd.DataFrame, dict]:
    scoped = flights[flights["origin"].isin(airports) & flights["dest"].isin(airports)]
    completed = scoped[scoped["status"] == "completed"]
    counts = {
        "rows_all": len(flights),
        "rows_in_scope": len(scoped),
        "rows_completed": len(completed),
        "cancelled_in_scope": int((scoped["status"] == "cancelled").sum()),
        "diverted_in_scope": int((scoped["status"] == "diverted").sum()),
    }
    return completed[KEEP], counts


def _summary(data: pd.DataFrame, counts: list[dict], airports: list[str]) -> dict:
    total = {k: sum(c[k] for c in counts) for k in counts[0]}
    return {
        **total,
        "airports": airports,
        "date_min": str(data["flight_date"].min().date()),
        "date_max": str(data["flight_date"].max().date()),
    }


def build_from_raw(raw: pd.DataFrame, top_n: int = TOP_N_AIRPORTS) -> tuple[pd.DataFrame, dict]:
    """Single-frame build (tests, synthetic data, one month)."""
    flights = add_features(build_rotations(normalise(raw)))
    airports = top_airports(flights["origin"], top_n)
    data, counts = _model_rows(flights, airports)
    data = data.reset_index(drop=True)
    return data, _summary(data, [counts], airports)


def build_from_zips(paths: list[Path], top_n: int = TOP_N_AIRPORTS) -> tuple[pd.DataFrame, dict]:
    paths = sorted(paths)
    # Pass 1: fix the airport set over the whole window.
    origins = pd.concat([read_month_raw(p)["Origin"] for p in paths], ignore_index=True)
    airports = top_airports(origins.str.strip(), top_n)
    del origins

    parts, counts, carry = [], [], None
    for path in paths:
        month = normalise(read_month_raw(path))
        first_day = month["flight_date"].min()
        combined = month if carry is None else pd.concat([carry, month], ignore_index=True)
        flights = add_features(build_rotations(combined))
        flights = flights[flights["flight_date"] >= first_day]
        part, c = _model_rows(flights, airports)
        parts.append(part)
        counts.append(c)
        carry = month[month["flight_date"] == month["flight_date"].max()]
        print(f"  {path.name}: {c['rows_completed']:,} modelling flights")

    data = pd.concat(parts, ignore_index=True)
    return data, _summary(data, counts, airports)
