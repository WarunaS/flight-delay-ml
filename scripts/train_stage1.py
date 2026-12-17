"""Stage 1: build the dataset, train the quantile models, evaluate on VALIDATION.

Models (proposal §9, rungs 1-3):
  naive_route_time   historical quantiles per route x 3-h block (the floor)
  lgbm_base          LightGBM quantile regression, no rotation features
  lgbm_rotation      LightGBM quantile regression, with rotation features (H1 ablation)

The test partition is NOT evaluated here. It is opened once, at Gate 4.

Examples:
    python scripts/train_stage1.py                      # every ZIP in data/raw/
    python scripts/train_stage1.py --zips data/raw/bts_2025_01.zip
    python scripts/train_stage1.py --synthetic          # pipeline smoke test only
"""

import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd

from flightdelay.config import INTERIM_DIR, MODELS_DIR, QUANTILES, RAW_DIR, REPORTS_DIR, TOP_N_AIRPORTS
from flightdelay.dataset import build_from_raw, build_from_zips
from flightdelay.evaluate import metrics_by_group, worst_group_coverage_error
from flightdelay.features import FEATURES_ALL, FEATURES_BASE, TARGET
from flightdelay.models import LGBMQuantileModel, NaiveQuantileBaseline
from flightdelay.split import assign_partitions, describe


def fmt_table(table: pd.DataFrame) -> str:
    cols = ["group", "n", "mae_median", "coverage_80", "coverage_90", "width_90"]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in table[cols].iterrows():
        lines.append(
            f"| {r['group']} | {int(r['n']):,} | {r['mae_median']:.1f} | "
            f"{r['coverage_80']:.1%} | {r['coverage_90']:.1%} | {r['width_90']:.1f} |"
        )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--zips", type=Path, nargs="*", help="BTS monthly ZIPs (default: data/raw/*.zip)")
    parser.add_argument("--synthetic", action="store_true", help="use synthetic data (smoke test only)")
    parser.add_argument("--tag", default="bts", help="dataset name used in output paths (bts, dataexpo, ...)")
    parser.add_argument("--top-n", type=int, default=TOP_N_AIRPORTS)
    parser.add_argument("--max-train-rows", type=int, default=3_000_000, help="subsample train if larger")
    args = parser.parse_args()

    started = time.time()
    if args.synthetic:
        from flightdelay.synthetic import make_raw

        tag = "synthetic"
        data, summary = build_from_raw(make_raw(), args.top_n)
    else:
        zips = args.zips or sorted([*RAW_DIR.glob("*.zip"), *RAW_DIR.glob("*.csv")])
        if not zips:
            print(f"No BTS ZIPs found in {RAW_DIR}. See README_1885.txt.", file=sys.stderr)
            return 2
        tag = args.tag
        data, summary = build_from_zips(zips, args.top_n)
    print(f"Dataset: {summary['rows_completed']:,} completed flights, "
          f"{summary['date_min']} to {summary['date_max']}")

    data["partition"] = assign_partitions(data)
    splits = describe(data, data["partition"])
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    data.to_parquet(INTERIM_DIR / f"model_table_{tag}.parquet", index=False)

    train = data[data["partition"] == "train"]
    if len(train) > args.max_train_rows:
        train = train.sample(args.max_train_rows, random_state=1885)
    valid = data[data["partition"] == "valid"]
    y_valid = valid[TARGET].to_numpy()

    models = [
        NaiveQuantileBaseline(),
        LGBMQuantileModel("lgbm_base", FEATURES_BASE),
        LGBMQuantileModel("lgbm_rotation", FEATURES_ALL),
    ]
    results, report_sections = {}, []
    for model in models:
        t0 = time.time()
        model.fit(train) if isinstance(model, NaiveQuantileBaseline) else model.fit(train, valid)
        table = metrics_by_group(y_valid, model.predict(valid), valid["regime"])
        results[model.name] = {
            "fit_seconds": round(time.time() - t0, 1),
            "worst_group_coverage_error_90": worst_group_coverage_error(table),
            "by_group": table.to_dict(orient="records"),
        }
        if isinstance(model, LGBMQuantileModel):
            model.save(MODELS_DIR / f"stage1_{tag}" / model.name)
        report_sections.append(f"### {model.name}\n\n{fmt_table(table)}\n")
        print(f"\n{model.name} ({results[model.name]['fit_seconds']}s)\n{fmt_table(table)}")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    payload = {"data": tag, "summary": summary, "splits": splits, "quantiles": QUANTILES, "results": results}
    (REPORTS_DIR / f"stage1_{tag}.json").write_text(json.dumps(payload, indent=2, default=str))
    warning = (
        "\n> **SYNTHETIC DATA — pipeline smoke test only. These numbers mean nothing.**\n"
        if args.synthetic
        else ""
    )
    split_lines = "\n".join(
        f"| {k} | {v['from']} → {v['to']} | {v['days']} | {v['rows']:,} |" for k, v in splits.items()
    )
    (REPORTS_DIR / f"stage1_{tag}.md").write_text(
        f"# Stage 1 — quantile models on the validation partition{warning}\n\n"
        f"Data: {summary['date_min']} to {summary['date_max']} · top {args.top_n} airports · "
        f"{summary['rows_completed']:,} completed flights "
        f"({summary['cancelled_in_scope']:,} cancelled and {summary['diverted_in_scope']:,} diverted, reported separately)\n\n"
        f"| Partition | Dates | Days | Flights |\n|---|---|---|---|\n{split_lines}\n\n"
        "Test partition not evaluated (opened once, at Gate 4). "
        "Delays in minutes; coverage is the share of flights whose actual delay fell inside the interval.\n\n"
        + "\n".join(report_sections)
    )
    print(f"\nDone in {time.time() - started:.0f}s. Report: reports/stage1_{tag}.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
