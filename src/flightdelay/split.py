"""Chronological, contiguous partitions by day (proposal §8).

Random row splitting is prohibited: the same aircraft, airports and weather days
would appear on both sides. Whole days go to one partition, in time order:
train -> calib -> valid -> test.
"""

import pandas as pd

from .config import SPLIT_FRACTIONS

PARTITIONS = ("train", "calib", "valid", "test")


def assign_partitions(df: pd.DataFrame, fractions: dict = SPLIT_FRACTIONS) -> pd.Series:
    if abs(sum(fractions.values()) - 1) > 1e-9:
        raise ValueError("split fractions must sum to 1")
    days = pd.Series(sorted(df["flight_date"].unique()))
    n = len(days)
    if n < len(PARTITIONS):
        raise ValueError(f"need at least {len(PARTITIONS)} days, got {n}")

    bounds, start = {}, 0
    for i, name in enumerate(PARTITIONS):
        size = n - start if i == len(PARTITIONS) - 1 else max(1, round(n * fractions[name]))
        bounds[name] = (days.iloc[start], days.iloc[min(start + size, n) - 1])
        start += size

    partition = pd.Series(pd.NA, index=df.index, dtype="string")
    for name, (first, last) in bounds.items():
        partition[df["flight_date"].between(first, last)] = name
    return partition


def describe(df: pd.DataFrame, partition: pd.Series) -> dict:
    out = {}
    for name in PARTITIONS:
        part = df[partition == name]
        out[name] = {
            "rows": len(part),
            "days": int(part["flight_date"].nunique()),
            "from": str(part["flight_date"].min().date()) if len(part) else None,
            "to": str(part["flight_date"].max().date()) if len(part) else None,
        }
    return out
