"""Load a BTS month and normalise it into one row per scheduled flight leg.

Times in BTS are local clock times at each airport, written as hhmm. Departure
and arrival therefore sit in different time zones, and the arrival can fall on
the next (or, rarely, previous) calendar day. The arrival date is recovered from
the scheduled elapsed time: the true arrival differs from "departure + elapsed"
only by the time-zone shift (under 12 hours in the US), so rounding the
difference to whole days finds the right date.

Cancelled and diverted flights are kept and labelled, never dropped: they are a
separate operational regime in the analysis.
"""

import io
import zipfile
from pathlib import Path

import pandas as pd

from .config import BTS_COLUMNS

ONE_DAY = pd.Timedelta(days=1)


def hhmm_to_minutes(values: pd.Series) -> pd.Series:
    """'0545' / 545 / '2400' -> minutes after midnight (2400 -> 1440)."""
    numeric = pd.to_numeric(values, errors="coerce")
    return (numeric // 100) * 60 + numeric % 100


def clean_tail(values: pd.Series) -> pd.Series:
    tails = values.astype("string").str.strip().str.upper()
    placeholder = tails.isin(["", "NA", "NAN", "NONE", "UNKNOW", "UNKNOWN"]) | tails.str.fullmatch(r"0+")
    return tails.mask(placeholder.fillna(True))


def normalise(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw[list(BTS_COLUMNS)].rename(columns=BTS_COLUMNS).copy()

    df["flight_date"] = pd.to_datetime(df["flight_date"])
    df["tail_number"] = clean_tail(df["tail_number"])
    for col in ("carrier", "origin", "dest"):
        df[col] = df[col].astype("string").str.strip()
    for col in ("crs_elapsed_min", "dep_delay_min", "arr_delay_min", "distance_mi"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["cancelled"] = pd.to_numeric(df["cancelled"], errors="coerce").fillna(0).astype(bool)
    df["diverted"] = pd.to_numeric(df["diverted"], errors="coerce").fillna(0).astype(bool)

    dep_min = hhmm_to_minutes(df.pop("crs_dep_hhmm"))
    arr_min = hhmm_to_minutes(df.pop("crs_arr_hhmm"))
    df["sched_dep"] = df["flight_date"] + pd.to_timedelta(dep_min, unit="min")

    arr_same_day = df["flight_date"] + pd.to_timedelta(arr_min, unit="min")
    expected_arr = df["sched_dep"] + pd.to_timedelta(df["crs_elapsed_min"], unit="min")
    day_shift = ((expected_arr - arr_same_day) / ONE_DAY).round()
    # Without an elapsed time, fall back to "an arrival clock time earlier than
    # the departure clock time means the next day".
    day_shift = day_shift.fillna((arr_min < dep_min).astype(float))
    df["sched_arr"] = arr_same_day + pd.to_timedelta(day_shift, unit="D")

    df["status"] = "completed"
    df.loc[df["diverted"], "status"] = "diverted"
    df.loc[df["cancelled"], "status"] = "cancelled"

    df["flight_id"] = (
        df["carrier"]
        + df["flight_number"].astype("string")
        + "_"
        + df["origin"]
        + "_"
        + df["sched_dep"].dt.strftime("%Y%m%d%H%M")
    )
    return df.reset_index(drop=True)


# The TranStats "Download" page (DL_SelectFields) names the same fields differently
# from the PREZIP monthly files. Map them onto the PREZIP names.
DOWNLOAD_PAGE_COLUMNS = {
    "FL_DATE": "FlightDate",
    "OP_UNIQUE_CARRIER": "Reporting_Airline",
    "OP_CARRIER_FL_NUM": "Flight_Number_Reporting_Airline",
    "TAIL_NUM": "Tail_Number",
    "ORIGIN": "Origin",
    "DEST": "Dest",
    "CRS_DEP_TIME": "CRSDepTime",
    "CRS_ARR_TIME": "CRSArrTime",
    "CRS_ELAPSED_TIME": "CRSElapsedTime",
    "DEP_DELAY": "DepDelay",
    "ARR_DELAY": "ArrDelay",
    "CANCELLED": "Cancelled",
    "DIVERTED": "Diverted",
    "DISTANCE": "Distance",
}


def _read_csv(fh) -> pd.DataFrame:
    header = pd.read_csv(fh, nrows=0).columns
    fh.seek(0)
    if set(BTS_COLUMNS) <= set(header):
        return pd.read_csv(fh, usecols=list(BTS_COLUMNS), dtype=str, low_memory=False)
    if set(DOWNLOAD_PAGE_COLUMNS) <= set(header):
        raw = pd.read_csv(fh, usecols=list(DOWNLOAD_PAGE_COLUMNS), dtype=str, low_memory=False)
        raw = raw.rename(columns=DOWNLOAD_PAGE_COLUMNS)
        # The download page writes dates like "1/1/2025 12:00:00 AM".
        raw["FlightDate"] = pd.to_datetime(raw["FlightDate"], format="mixed").dt.strftime("%Y-%m-%d")
        return raw[list(BTS_COLUMNS)]
    missing = sorted(set(DOWNLOAD_PAGE_COLUMNS) - set(header))
    raise ValueError(
        "Unrecognised BTS file. If it came from the TranStats Download page, tick these fields: "
        + ", ".join(missing)
    )


def read_month_raw(path: Path) -> pd.DataFrame:
    """Read one BTS month: a PREZIP ZIP, a ZIP from the TranStats Download page, or a plain CSV."""
    path = Path(path)
    if path.suffix.lower() == ".csv":
        with path.open("rb") as fh:
            return _read_csv(fh)
    with zipfile.ZipFile(path) as zf:
        csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if len(csv_names) != 1:
            raise ValueError(f"Expected one CSV in {path}, found {csv_names}")
        with zf.open(csv_names[0]) as fh:
            return _read_csv(io.BytesIO(fh.read()))


def read_month_zip(path: Path) -> pd.DataFrame:
    return normalise(read_month_raw(path))


def write_raw_zip(raw: pd.DataFrame, path: Path) -> None:
    """Write raw BTS columns in the same ZIP-with-one-CSV layout BTS uses."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(path.with_suffix(".csv").name, raw.to_csv(index=False))
