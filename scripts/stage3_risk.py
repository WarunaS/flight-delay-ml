"""Stage 3: connection risk p = 1 - F(T), its reliability, and the decision
simulation (H4), with an MCT sensitivity sweep.

    python scripts/stage3_risk.py                  # real data, validation
    python scripts/stage3_risk.py --final          # real data, test (Gate 4)
    python scripts/stage3_risk.py --data synthetic
"""

import argparse
import json

import numpy as np

from flightdelay.config import COST_RATIOS, DEFAULT_MCT_MIN, MCT_SWEEP, REPORTS_DIR
from flightdelay.connections import build_connections
from flightdelay.decision import simulate
from flightdelay.pipeline import calibrated_predictions, load_model, load_table, open_partition
from flightdelay.risk import brier, miss_probability, reliability

METHODS = ("uncalibrated", "pooled", "mondrian")


def score(conn, predictions, levels):
    out = {}
    for m in METHODS:
        p = miss_probability(levels, predictions[m][conn["a_row"].to_numpy()], conn["slack_min"].to_numpy())
        curve, ece = reliability(p, conn["missed"].to_numpy())
        by_regime = {
            str(g): brier(p[(conn["a_regime"] == g).to_numpy()], conn.loc[conn["a_regime"] == g, "missed"].to_numpy())
            for g in sorted(conn["a_regime"].unique())
        }
        out[m] = {"p": p, "brier": brier(p, conn["missed"].to_numpy()), "ece": ece, "curve": curve, "brier_by_regime": by_regime}
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--data", default="bts")
    parser.add_argument("--model", default="lgbm_rotation")
    parser.add_argument("--final", action="store_true")
    args = parser.parse_args()

    partition = "test" if args.final else "valid"
    table = load_table(args.data)
    target = open_partition(table, partition, args.data, args.final)
    model = load_model(args.data, args.model)
    predictions, _ = calibrated_predictions(table, model, target)
    levels = np.array(model.quantiles)
    median_col = list(model.quantiles).index(0.5)

    conn = build_connections(target)
    if conn.empty:
        print("No connections could be built.")
        return 1
    scores = score(conn, predictions, levels)
    median = predictions["mondrian"][conn["a_row"].to_numpy(), median_col]
    decisions = {
        m: simulate(scores[m]["p"], median, conn["slack_min"].to_numpy(), conn["missed"].to_numpy())
        for m in METHODS
    }

    sweep = []
    for mct in MCT_SWEEP:
        c = build_connections(target, mct_override=mct)
        s = score(c, predictions, levels)
        d = simulate(s["mondrian"]["p"], predictions["mondrian"][c["a_row"].to_numpy(), median_col],
                     c["slack_min"].to_numpy(), c["missed"].to_numpy(), ratios=(0.3,))[0]
        sweep.append({"mct": mct, "n": len(c), "miss_rate": float(c["missed"].mean()),
                      **{f"brier_{m}": s[m]["brier"] for m in METHODS},
                      "cost_calibrated_r03": d["calibrated"], "cost_point_r03": d["point"]})

    # ---- report --------------------------------------------------------------
    warning = "\n> **SYNTHETIC DATA: pipeline check only. These numbers mean nothing.**\n" if args.data == "synthetic" else ""
    lines = [f"# Stage 3: connection risk and decisions on the {partition.upper()} partition{warning}", ""]
    lines += [
        f"{len(conn):,} constructed same-carrier connections; observed timing-failure rate "
        f"{conn['missed'].mean():.1%}. MCT: data/reference/mct.csv where listed, otherwise the declared "
        f"default of {DEFAULT_MCT_MIN} min.",
        "",
        "## Reliability of p = 1 − F(T)",
        "",
        "| Method | Brier (lower is better) | Expected calibration error |",
        "|---|---|---|",
    ]
    lines += [f"| {m} | {scores[m]['brier']:.4f} | {scores[m]['ece']:.4f} |" for m in METHODS]
    lines += ["", "Brier by rotation regime of the arriving flight:", "", "| Regime | " + " | ".join(METHODS) + " |", "|---|" + "---|" * len(METHODS)]
    for g in scores["pooled"]["brier_by_regime"]:
        lines.append(f"| {g} | " + " | ".join(f"{scores[m]['brier_by_regime'][g]:.4f}" for m in METHODS) + " |")
    lines += ["", "Reliability curve (Mondrian): predicted vs observed miss rate per bin", "", "| Bin | n | Mean p | Observed |", "|---|---|---|---|"]
    lines += [f"| {r['bin']} | {r['n']:,} | {r['mean_p']:.3f} | {r['observed']:.3f} |" for r in scores["mondrian"]["curve"]]
    lines += [
        "",
        "## Decision simulation (H4): expected cost per connection, miss cost = 1",
        "",
        "Assumed costs, swept. 'Calibrated' protects when p > cost ratio; 'point' protects when the median predicted delay exceeds the slack.",
        "",
        "| Cost ratio | Calibrated (Mondrian) | Calibrated (pooled) | Point estimate | Never | Always |",
        "|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(COST_RATIOS):
        mo, po = decisions["mondrian"][i], decisions["pooled"][i]
        lines.append(f"| {r} | {mo['calibrated']:.4f} | {po['calibrated']:.4f} | {mo['point']:.4f} | {mo['never']:.4f} | {mo['always']:.4f} |")
    lines += ["", "## MCT sensitivity", "", "| MCT (min) | Connections | Miss rate | Brier pooled | Brier Mondrian | Cost calibrated (r=0.3) | Cost point (r=0.3) |", "|---|---|---|---|---|---|---|"]
    lines += [
        f"| {s['mct']} | {s['n']:,} | {s['miss_rate']:.1%} | {s['brier_pooled']:.4f} | {s['brier_mondrian']:.4f} | {s['cost_calibrated_r03']:.4f} | {s['cost_point_r03']:.4f} |"
        for s in sweep
    ]
    report = "\n".join(lines) + "\n"

    tag = f"{args.data}_{partition}"
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / f"stage3_{tag}.md").write_text(report)
    payload = {
        "partition": partition,
        "connections": len(conn),
        "miss_rate": float(conn["missed"].mean()),
        "scores": {m: {k: v for k, v in s.items() if k != "p"} for m, s in scores.items()},
        "decisions": decisions,
        "mct_sweep": sweep,
    }
    (REPORTS_DIR / f"stage3_{tag}.json").write_text(json.dumps(payload, indent=2))
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
