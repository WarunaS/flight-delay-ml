"""Run Gate 1 on one BTS month.

Examples:
    python scripts/gate1.py 2025 1
    python scripts/gate1.py 2025 1 --zip ~/Downloads/On_Time_..._2025_1.zip
    python scripts/gate1.py 2025 1 --zip data/sample/bts_sample_2025_01.zip --no-sample
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from flightdelay.config import INTERIM_DIR, REPORTS_DIR, SAMPLE_DIR
from flightdelay.download import DownloadError, download_month
from flightdelay.gate1 import compute_stats, render_markdown
from flightdelay.ingest import normalise, read_month_raw, write_raw_zip
from flightdelay.rotation import build_rotations


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("year", type=int)
    parser.add_argument("month", type=int)
    parser.add_argument("--zip", type=Path, help="use this BTS ZIP instead of downloading")
    parser.add_argument("--sample-frac", type=float, default=0.02, help="share of tails kept in the sample")
    parser.add_argument("--no-sample", action="store_true", help="do not write data/sample/")
    args = parser.parse_args()

    tag = f"{args.year}_{args.month:02d}"
    if args.zip:
        zip_path = args.zip.expanduser()
    else:
        try:
            zip_path = download_month(args.year, args.month)
        except DownloadError as exc:
            print(exc, file=sys.stderr)
            return 2

    raw = read_month_raw(zip_path)
    flights = build_rotations(normalise(raw))
    stats = compute_stats(flights)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / f"gate1_{tag}.md").write_text(render_markdown(stats, str(zip_path)))
    (REPORTS_DIR / f"gate1_{tag}.json").write_text(json.dumps(stats, indent=2))
    flights.to_parquet(INTERIM_DIR / f"flights_rotations_{tag}.parquet", index=False)

    if not args.no_sample:
        # Sample whole aircraft, not rows, so every sampled rotation stays intact.
        tails = raw["Tail_Number"].dropna().unique()
        rng = np.random.default_rng(1885)
        keep = rng.choice(tails, size=max(1, int(len(tails) * args.sample_frac)), replace=False)
        write_raw_zip(raw[raw["Tail_Number"].isin(keep)], SAMPLE_DIR / f"bts_sample_{tag}.zip")

    print(render_markdown(stats, str(zip_path)))
    return 0 if stats["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
