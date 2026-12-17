"""Stage 2: pooled vs rotation-conditional (Mondrian) conformal calibration.

Settles H2 and H3 (proposal §6) with the decisive statistic: worst-group coverage
error at 90%, pooled vs Mondrian, with bootstrap CIs over days, against the
mean-width cost. Includes the permuted-label negative control.

Runs on VALIDATION by default. `--final` evaluates the test partition (Gate 4):
do that once, after every design choice is frozen.

    python scripts/stage2_conformal.py             # real data, validation
    python scripts/stage2_conformal.py --final     # real data, test (Gate 4)
    python scripts/stage2_conformal.py --data synthetic
"""

import argparse
import json

import numpy as np

from flightdelay.config import MODELS_DIR, REPORTS_DIR
from flightdelay.evaluate import INTERVALS, metrics_by_group
from flightdelay.features import TARGET
from flightdelay.pipeline import METHODS, calibrated_predictions, load_model, load_table, open_partition
from flightdelay.uncertainty import bootstrap_interval_stats

LABELS = {
    "uncalibrated": "LightGBM quantiles, no conformal",
    "pooled": "Split conformal, pooled",
    "mondrian": "Mondrian conformal by rotation regime",
    "mondrian_permuted": "Negative control: Mondrian on permuted labels",
}


def ci(pair, pct=True):
    f = (lambda v: f"{v * 100:.1f}") if pct else (lambda v: f"{v:.1f}")
    return f"[{f(pair[0])}, {f(pair[1])}]"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--data", default="bts", help="dataset tag used in Stage 1 (bts, dataexpo or synthetic)")
    parser.add_argument("--model", default="lgbm_rotation")
    parser.add_argument("--final", action="store_true", help="evaluate the test partition (Gate 4)")
    args = parser.parse_args()

    partition = "test" if args.final else "valid"
    table = load_table(args.data)
    target = open_partition(table, partition, args.data, args.final)
    model = load_model(args.data, args.model)
    predictions, calibrators = calibrated_predictions(table, model, target)
    y = target[TARGET].to_numpy()
    qi = {round(a, 3): i for i, a in enumerate(model.quantiles)}

    results = {}
    for label, (lo, hi) in INTERVALS.items():
        intervals = {m: (predictions[m][:, qi[lo]], predictions[m][:, qi[hi]]) for m in METHODS}
        results[label] = bootstrap_interval_stats(
            target["flight_date"], target["regime"], y, intervals, int(label) / 100, reference="pooled"
        )
    by_regime = {m: metrics_by_group(y, predictions[m], target["regime"], model.quantiles) for m in METHODS}

    # The main model keeps the plain names; other base models get a suffix.
    suffix = "" if args.model == "lgbm_rotation" else f"_{args.model}"
    out_dir = MODELS_DIR / f"stage2_{args.data}{suffix}"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "calibrators.json").write_text(
        json.dumps({k: c.to_dict() for k, c in calibrators.items()}, indent=2)
    )

    # ---- report --------------------------------------------------------------
    r90 = results["90"]["methods"]
    decisive = [
        "| Method | Coverage | Worst-group coverage error | Mean width (min) | Worst-group error reduction vs pooled |",
        "|---|---|---|---|---|",
    ]
    for m in METHODS:
        s = r90[m]
        reduction = (
            f"{s['wge_reduction_vs_pooled'] * 100:+.1f} pts {ci(s['wge_reduction_ci'])}" if m != "pooled" else "—"
        )
        decisive.append(
            f"| {LABELS[m]} | {s['coverage']:.1%} {ci(s['coverage_ci'])} | "
            f"{s['worst_group_error'] * 100:.1f} pts {ci(s['worst_group_error_ci'])} ({s['worst_group']}) | "
            f"{s['mean_width']:.1f} {ci(s['mean_width_ci'], pct=False)} | {reduction} |"
        )

    regime_lines = []
    for label in INTERVALS:
        regime_lines.append(f"\n#### {label}% target\n\n| Regime | n | " + " | ".join(METHODS) + " |")
        regime_lines.append("|---|---|" + "---|" * len(METHODS))
        base = by_regime["pooled"]
        for i, row in base.iterrows():
            cells = [f"{by_regime[m].loc[i, f'coverage_{label}']:.1%}" for m in METHODS]
            regime_lines.append(f"| {row['group']} | {int(row['n']):,} | " + " | ".join(cells) + " |")

    mondrian = calibrators["mondrian"].to_dict()
    sizes = ", ".join(f"{g}: {n:,}" for g, n in mondrian["group_sizes"].items())
    fallback = ", ".join(mondrian["fallback_groups"]) or "none"
    neg = r90["mondrian_permuted"]["wge_reduction_ci"]
    neg_ok = neg[0] <= 0 <= neg[1] or neg[1] < 0
    warning = "\n> **SYNTHETIC DATA: pipeline check only. These numbers mean nothing.**\n" if args.data == "synthetic" else ""

    report = f"""# Stage 2: conformal calibration on the {partition.upper()} partition{warning}

Base model: `{args.model}`. Calibration partition: {sum(mondrian['group_sizes'].values()):,} flights
(per regime: {sizes}). Regimes below the pre-registered minimum, using the pooled correction: {fallback}.
Intervals: 95% bootstrap CIs over {results['90']['days']} days ({results['90']['replicates']} replicates).

## The decisive table: 90% target

{chr(10).join(decisive)}

Negative control: the reduction under permuted labels {'is not significantly positive, as required.' if neg_ok else 'is significantly positive: the grouping may not be what drives the result. Investigate before claiming H3.'}

## Coverage by regime
{chr(10).join(regime_lines)}
"""
    tag = f"{args.data}_{partition}{suffix}"
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / f"stage2_{tag}.md").write_text(report)
    (REPORTS_DIR / f"stage2_{tag}.json").write_text(
        json.dumps(
            {"partition": partition, "results": results, "by_regime": {m: t.to_dict("records") for m, t in by_regime.items()}},
            indent=2,
            default=lambda o: o.item() if isinstance(o, np.generic) else str(o),
        )
    )
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
