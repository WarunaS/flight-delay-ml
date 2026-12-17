"""Gate 1: does tail-number rotation reconstruct well enough to carry the project?

Two numbers decide the gate (thresholds in config.py):
  * tail coverage - share of operated flights that carry a usable tail number;
  * continuity    - among consecutive legs of one tail inside the turnaround
                    window, the share where the aircraft departs from the airport
                    it last arrived at. Breaks mean missing legs or bad tails.

The inbound match rate (share of legs with a linked inbound leg) is reported
too. It is not a quality score: first legs of the day have no inbound by design.
"""

import pandas as pd

from .config import GATE1_MIN_CONTINUITY, GATE1_MIN_TAIL_COVERAGE


def _rate(numerator: float, denominator: float) -> float:
    return float(numerator) / float(denominator) if denominator else float("nan")


def compute_stats(flights: pd.DataFrame) -> dict:
    """`flights` must already have rotation columns (see rotation.build_rotations)."""
    n = len(flights)
    operated = flights.loc[~flights["cancelled"]]
    chainable = operated.loc[operated["tail_number"].notna()]
    linked = chainable.loc[chainable["has_inbound"].fillna(False).astype(bool)]

    in_window = chainable["chk_pair_in_window"].astype("boolean").fillna(False).astype(bool)
    window_pairs = chainable.loc[in_window]
    continuous_pairs = window_pairs["chk_pair_continuous"].astype(bool).sum()

    duplicates = chainable.duplicated(["tail_number", "sched_dep"], keep=False).sum()
    depth_counts = (
        chainable["rotation_depth"].clip(upper=6).value_counts().sort_index().astype(int)
    )
    turnaround = linked["sched_turnaround_min"].quantile([0.05, 0.25, 0.5, 0.75, 0.95])

    stats = {
        "rows": n,
        "date_min": str(flights["flight_date"].min().date()),
        "date_max": str(flights["flight_date"].max().date()),
        "carriers": int(flights["carrier"].nunique()),
        "airports": int(pd.concat([flights["origin"], flights["dest"]]).nunique()),
        "tails": int(chainable["tail_number"].nunique()),
        "cancelled_rate": _rate(flights["cancelled"].sum(), n),
        "diverted_rate": _rate(flights["diverted"].sum(), n),
        "operated_rows": len(operated),
        "tail_coverage": _rate(len(chainable), len(operated)),
        "duplicate_tail_departures": int(duplicates),
        "window_pairs": len(window_pairs),
        "continuity": _rate(continuous_pairs, len(window_pairs)),
        "inbound_match_rate": _rate(len(linked), len(chainable)),
        "inbound_delay_known_rate": _rate(linked["inbound_arr_delay_min"].notna().sum(), len(linked)),
        "rotation_depth_counts": {
            ("6+" if k == 6 else str(int(k))): int(v) for k, v in depth_counts.items()
        },
        "turnaround_min_quantiles": {f"p{int(q * 100)}": float(v) for q, v in turnaround.items()},
        "thresholds": {
            "tail_coverage": GATE1_MIN_TAIL_COVERAGE,
            "continuity": GATE1_MIN_CONTINUITY,
        },
    }
    stats["passed"] = bool(
        stats["tail_coverage"] >= GATE1_MIN_TAIL_COVERAGE
        and stats["continuity"] >= GATE1_MIN_CONTINUITY
    )
    return stats


def render_markdown(stats: dict, source: str) -> str:
    pct = lambda x: f"{x:.2%}"  # noqa: E731
    th = stats["thresholds"]
    verdict = "PASS" if stats["passed"] else "FAIL"
    depth = " · ".join(f"{k}: {v:,}" for k, v in stats["rotation_depth_counts"].items())
    turn = " · ".join(f"{k} {v:.0f}" for k, v in stats["turnaround_min_quantiles"].items())
    return f"""# Gate 1 — rotation reconstruction: **{verdict}**

Source: `{source}`
Period: {stats['date_min']} to {stats['date_max']}

| Measure | Value | Threshold |
|---|---|---|
| Tail coverage (operated flights with a tail number) | {pct(stats['tail_coverage'])} | ≥ {pct(th['tail_coverage'])} |
| Continuity (same-rotation legs where origin = previous dest) | {pct(stats['continuity'])} | ≥ {pct(th['continuity'])} |
| Inbound match rate (legs with a linked inbound leg) | {pct(stats['inbound_match_rate'])} | reported only |
| Inbound arrival delay known (linked legs) | {pct(stats['inbound_delay_known_rate'])} | reported only |

## Data
- Rows: {stats['rows']:,} · operated: {stats['operated_rows']:,}
- Carriers: {stats['carriers']} · airports: {stats['airports']} · tails: {stats['tails']:,}
- Cancelled: {pct(stats['cancelled_rate'])} · diverted: {pct(stats['diverted_rate'])}
- Same tail with identical scheduled departure (duplicates): {stats['duplicate_tail_departures']:,}
- Consecutive same-tail pairs inside the turnaround window: {stats['window_pairs']:,}

## Rotation shape
- Legs by rotation depth: {depth}
- Scheduled turnaround on linked legs (minutes): {turn}
"""
