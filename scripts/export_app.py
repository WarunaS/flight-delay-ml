"""Export example flights with calibrated quantiles as JSON for the mobile demo.

The shape matches the app's design POC (src/features/delay-risk-poc/types.ts):
each flight carries `quantiles.rotationAware` (Mondrian) and `quantiles.pooled`
as [{level, minutes}], so real model output can replace the hand-written mocks.

    python scripts/export_app.py                  # real data, validation flights
    python scripts/export_app.py --data synthetic
"""

import argparse
import json

import numpy as np
import pandas as pd

from flightdelay.config import REPORTS_DIR
from flightdelay.features import REGIMES, TARGET
from flightdelay.pipeline import calibrated_predictions, load_model, load_table, open_partition

APP_REGIME = {
    "first_leg": "firstLeg",
    "inbound_on_time": "inboundOnTime",
    "inbound_late_slack": "inboundLateSlack",
    "inbound_late_tight": "inboundLateTight",
}


def quantile_points(levels, row) -> list[dict]:
    return [{"level": float(l), "minutes": int(round(m))} for l, m in zip(levels, row)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--data", default="bts")
    parser.add_argument("--model", default="lgbm_rotation")
    parser.add_argument("--per-regime", type=int, default=3)
    args = parser.parse_args()

    table = load_table(args.data)
    target = open_partition(table, "valid", args.data, final=False)
    model = load_model(args.data, args.model)
    predictions, _ = calibrated_predictions(table, model, target)
    levels = model.quantiles
    rng = np.random.default_rng(1885)

    flights = []
    for regime in REGIMES:
        rows = np.flatnonzero((target["regime"] == regime).to_numpy())
        for i in rng.choice(rows, size=min(args.per_regime, len(rows)), replace=False) if len(rows) else []:
            f = target.iloc[i]
            inbound = None
            if f["has_inbound_f"] == 1 and isinstance(f["inbound_flight_id"], str):
                code, origin = f["inbound_flight_id"].split("_")[:2]
                inbound = {
                    "flightCode": code,
                    "from": origin,
                    "delayMin": int(round(f["inbound_delay_obs"])),
                    "turnaroundMin": int(round(f["sched_turnaround_min"])),
                }
            flights.append(
                {
                    "id": f["flight_id"],
                    "flightCode": f"{f['carrier']} {f['flight_number']}",
                    "from": f["origin"],
                    "to": f["dest"],
                    "date": str(pd.Timestamp(f["flight_date"]).date()),
                    "depLocal": pd.Timestamp(f["sched_dep"]).strftime("%H:%M"),
                    "arrLocal": pd.Timestamp(f["sched_arr"]).strftime("%H:%M"),
                    "forecast": {
                        "kind": "estimate",
                        "regime": APP_REGIME[regime],
                        "inbound": inbound,
                        "quantiles": {
                            "rotationAware": quantile_points(levels, predictions["mondrian"][i]),
                            "pooled": quantile_points(levels, predictions["pooled"][i]),
                        },
                    },
                    "actualArrDelayMin": int(round(f[TARGET])),
                }
            )

    payload = {
        "source": args.data,
        "model": args.model,
        "note": "Validation-partition flights. Quantiles are calibrated arrival delay in minutes.",
        "flights": flights,
    }
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out = REPORTS_DIR / f"app_export_{args.data}.json"
    out.write_text(json.dumps(payload, indent=2))
    print(f"Wrote {len(flights)} flights to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
