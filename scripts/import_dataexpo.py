"""Import BTS on-time data from the ASA Data Expo 2009 archive (Harvard Dataverse).

Why: TranStats (transtats.bts.gov) refuses connections from outside the US. The
American Statistical Association republished the same BTS on-time records for
1987 to April 2008, with tail numbers, on Harvard Dataverse, which is reachable
worldwide:

    American Statistical Association (2008) Data Expo 2009: Airline on time data.
    Harvard Dataverse. https://doi.org/10.7910/DVN/HG7NV7

This script downloads one year, renames the columns to the TranStats PREZIP
names the pipeline uses, and writes one file per month:
data/raw/dataexpo/bts_YYYY_MM.zip (kept apart from the main 2024-25 data).
Run it with DATA=dataexpo RAW=data/raw/dataexpo scripts/run_all.sh.

    python scripts/import_dataexpo.py 2007 2008
    python scripts/import_dataexpo.py 2008 --months 1
"""

import argparse
import bz2
from pathlib import Path

import pandas as pd
import requests

from flightdelay.config import RAW_DIR
from flightdelay.ingest import write_raw_zip

DATAVERSE_FILE = "https://dataverse.harvard.edu/api/access/datafile/{file_id}"
# File ids in dataset doi:10.7910/DVN/HG7NV7 (listed via the Dataverse API, 2026-12-14).
FILE_IDS = {2003: 1374926, 2004: 1374925, 2005: 1374923, 2006: 1374922, 2007: 1374918, 2008: 1374917}

COLUMNS = {
    "UniqueCarrier": "Reporting_Airline",
    "FlightNum": "Flight_Number_Reporting_Airline",
    "TailNum": "Tail_Number",
    "Origin": "Origin",
    "Dest": "Dest",
    "CRSDepTime": "CRSDepTime",
    "CRSArrTime": "CRSArrTime",
    "CRSElapsedTime": "CRSElapsedTime",
    "DepDelay": "DepDelay",
    "ArrDelay": "ArrDelay",
    "Cancelled": "Cancelled",
    "Diverted": "Diverted",
    "Distance": "Distance",
}


def download(year: int) -> Path:
    target = RAW_DIR / "dataexpo" / f"{year}.csv.bz2"
    if target.exists():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".part")
    with requests.get(DATAVERSE_FILE.format(file_id=FILE_IDS[year]), stream=True, timeout=120) as r:
        r.raise_for_status()
        with partial.open("wb") as fh:
            for chunk in r.iter_content(chunk_size=1 << 20):
                fh.write(chunk)
    partial.rename(target)
    return target


def convert(year: int, months: list[int] | None) -> list[Path]:
    path = download(year)
    with bz2.open(path, "rt") as fh:
        df = pd.read_csv(fh, usecols=["Year", "Month", "DayofMonth", *COLUMNS], dtype=str, keep_default_na=False)
    df["FlightDate"] = (
        df["Year"] + "-" + df["Month"].str.zfill(2) + "-" + df["DayofMonth"].str.zfill(2)
    )
    df = df.rename(columns=COLUMNS).replace({"NA": ""})
    written = []
    for month, part in df.groupby(df["Month"].astype(int)):
        if months and month not in months:
            continue
        out = RAW_DIR / "dataexpo" / f"bts_{year}_{month:02d}.zip"
        write_raw_zip(part[["FlightDate", *COLUMNS.values()]], out)
        written.append(out)
        print(f"{out.name}: {len(part):,} flights")
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("years", type=int, nargs="+", choices=sorted(FILE_IDS))
    parser.add_argument("--months", type=int, nargs="*", help="only these months (1-12)")
    args = parser.parse_args()
    for year in args.years:
        convert(year, args.months)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
