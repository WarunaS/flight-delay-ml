"""SYNTHETIC BTS-shaped data, for testing the pipeline only. Never for results.

It mimics the one mechanism the project is about: a late aircraft passes its
delay on to its next leg when the turnaround cannot absorb it. Airport-day
"weather" shocks add the day-level correlation real data has. All airports share
one time zone, so local times are simple.
"""

import numpy as np
import pandas as pd

AIRPORTS = [f"A{i:02d}" for i in range(14)]
CARRIERS = ["XA", "XB", "XC"]
MIN_TURN = 25  # minutes an aircraft needs on the ground


def _hhmm(minutes: float) -> str:
    m = int(minutes) % 1440
    return f"{m // 60:02d}{m % 60:02d}"


def make_raw(n_days: int = 60, n_tails: int = 150, seed: int = 0, start: str = "2025-01-01") -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start, periods=n_days, freq="D")
    rows = []
    for day, date in enumerate(dates):
        shock = rng.exponential(4, size=len(AIRPORTS)) * (rng.random(len(AIRPORTS)) < 0.15) * 6
        for tail in range(n_tails):
            carrier = CARRIERS[tail % len(CARRIERS)]
            loc = int(rng.integers(len(AIRPORTS)))
            clock = float(rng.integers(360, 540))
            carry = 0.0  # minutes the aircraft is late when it should be ready
            for leg in range(int(rng.integers(2, 6))):
                dest = int((loc + rng.integers(1, len(AIRPORTS))) % len(AIRPORTS))
                elapsed = float(rng.integers(60, 240))
                own = rng.exponential(7) - 5 + shock[loc] + (6 if clock > 1080 else 0) * rng.random()
                dep_delay = round(max(own, carry))
                arr_delay = round(dep_delay + rng.normal(-4, 7) + shock[dest] * 0.5)
                cancelled = rng.random() < 0.01
                diverted = not cancelled and rng.random() < 0.002
                rows.append(
                    {
                        "FlightDate": date.strftime("%Y-%m-%d"),
                        "Reporting_Airline": carrier,
                        "Flight_Number_Reporting_Airline": str(1000 + tail * 10 + leg),
                        "Tail_Number": f"N{tail:03d}{carrier}",
                        "Origin": AIRPORTS[loc],
                        "Dest": AIRPORTS[dest],
                        "CRSDepTime": _hhmm(clock),
                        "CRSArrTime": _hhmm(clock + elapsed),
                        "CRSElapsedTime": str(int(elapsed)),
                        "DepDelay": "" if cancelled else str(dep_delay),
                        "ArrDelay": "" if cancelled or diverted else str(arr_delay),
                        "Cancelled": "1" if cancelled else "0",
                        "Diverted": "1" if diverted else "0",
                        "Distance": str(int(elapsed * 7)),
                    }
                )
                if cancelled or diverted:
                    break
                turn = float(rng.integers(30, 100))
                carry = max(0.0, arr_delay + MIN_TURN - turn)
                clock += elapsed + turn
                loc = dest
                if clock > 1320:
                    break
    return pd.DataFrame(rows)
