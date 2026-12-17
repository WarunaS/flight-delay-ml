"""Import recent BTS on-time data from a public Hugging Face mirror.

Why: TranStats (transtats.bts.gov) refuses connections from outside the US. The
Hugging Face dataset `rwcitek/bts` republishes the BTS Reporting Carrier On-Time
Performance table (all 109 columns, tail numbers included) as one Parquet file
per month, March 2021 onwards. The records themselves are BTS's (US public
domain); cite BTS as the source and the mirror as the access route:

    Bureau of Transportation Statistics (2024-2025) Reporting Carrier On-Time
    Performance. Accessed via https://huggingface.co/datasets/rwcitek/bts

This script downloads the requested months, keeps the columns the pipeline uses,
and writes one file per month in the same layout as a TranStats PREZIP:
data/raw/bts_YYYY_MM.zip. Everything downstream is unchanged.

    python scripts/import_hf.py 2024 2025
    python scripts/import_hf.py 2025 --months 1 2
"""

import argparse
from pathlib import Path

import pandas as pd
import requests

from flightdelay.config import BTS_COLUMNS, RAW_DIR
from flightdelay.ingest import write_raw_zip

REPO = "rwcitek/bts"
TREE_API = "https://huggingface.co/api/datasets/" + REPO + "/tree/main/BTS/Year={year}/Month={month}"
FILE_URL = "https://huggingface.co/datasets/" + REPO + "/resolve/main/{path}"
CACHE_DIR = RAW_DIR / "hf"


def month_file(year: int, month: int) -> str:
    r = requests.get(TREE_API.format(year=year, month=month), timeout=60)
    r.raise_for_status()
    files = [x["path"] for x in r.json() if x["type"] == "file" and x["path"].endswith(".parquet")]
    if len(files) != 1:
        raise RuntimeError(f"{year}-{month:02d}: expected one Parquet file in the mirror, found {files}")
    return files[0]


def download(year: int, month: int) -> Path:
    target = CACHE_DIR / f"{year}_{month:02d}.parquet"
    if target.exists():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".part")
    with requests.get(FILE_URL.format(path=month_file(year, month)), stream=True, timeout=300) as r:
        r.raise_for_status()
        with partial.open("wb") as fh:
            for chunk in r.iter_content(chunk_size=1 << 20):
                fh.write(chunk)
    partial.rename(target)
    return target


def convert(year: int, month: int) -> Path:
    df = pd.read_parquet(download(year, month), columns=list(BTS_COLUMNS))
    df["FlightDate"] = pd.to_datetime(df["FlightDate"]).dt.strftime("%Y-%m-%d")
    # Integers stay integers in the CSV ("4628", not "4628.0").
    df["Flight_Number_Reporting_Airline"] = df["Flight_Number_Reporting_Airline"].astype("Int64")
    bad = df["FlightDate"].str[:7] != f"{year}-{month:02d}"
    if bad.any():
        raise RuntimeError(f"{year}-{month:02d}: {int(bad.sum())} rows from another month")
    out = RAW_DIR / f"bts_{year}_{month:02d}.zip"
    write_raw_zip(df, out)
    print(f"{out.name}: {len(df):,} flights, tail filled {df['Tail_Number'].notna().mean():.1%}")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("years", type=int, nargs="+")
    parser.add_argument("--months", type=int, nargs="*", help="only these months (1-12)")
    args = parser.parse_args()
    for year in args.years:
        for month in args.months or range(1, 13):
            convert(year, month)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
