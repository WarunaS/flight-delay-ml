"""Paths and fixed settings shared by every pipeline step."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
INTERIM_DIR = DATA_DIR / "interim"
SAMPLE_DIR = DATA_DIR / "sample"
REPORTS_DIR = PROJECT_ROOT / "reports"

# US BTS "Reporting Carrier On-Time Performance (1987-present)", one ZIP per month.
BTS_URL_TEMPLATE = (
    "https://transtats.bts.gov/PREZIP/"
    "On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{year}_{month}.zip"
)

# Raw BTS column -> project column. Only these columns are read.
BTS_COLUMNS = {
    "FlightDate": "flight_date",
    "Reporting_Airline": "carrier",
    "Flight_Number_Reporting_Airline": "flight_number",
    "Tail_Number": "tail_number",
    "Origin": "origin",
    "Dest": "dest",
    "CRSDepTime": "crs_dep_hhmm",
    "CRSArrTime": "crs_arr_hhmm",
    "CRSElapsedTime": "crs_elapsed_min",
    "DepDelay": "dep_delay_min",
    "ArrDelay": "arr_delay_min",
    "Cancelled": "cancelled",
    "Diverted": "diverted",
    "Distance": "distance_mi",
}

# Rotation chaining rules (Gate 1). Two consecutive legs of one tail are linked
# when the second departs from where the first arrived, and the scheduled ground
# time between them is inside this window. A longer gap starts a new rotation,
# so an overnight stop (typically 7-10 h) makes the next morning's leg a
# "first flight of the day". 6 h is a design choice: report a sensitivity check.
MIN_TURNAROUND_MIN = 0
MAX_TURNAROUND_MIN = 6 * 60

# Gate 1 pass thresholds. Chosen up front so the gate cannot be argued after the
# fact; agree them with the supervisor and record any change in docs/progress-log.md.
GATE1_MIN_TAIL_COVERAGE = 0.95  # share of operated flights with a usable tail number
GATE1_MIN_CONTINUITY = 0.90  # share of same-day consecutive legs where dest == next origin

MODELS_DIR = PROJECT_ROOT / "models"

# ---- Stage 1: dataset, features, models -------------------------------------

# Scope (proposal §7): the busiest US airports. Rotations are built on ALL flights
# first (aircraft pass through small airports), then the modelling set is filtered.
TOP_N_AIRPORTS = 40

# The prediction is made this many minutes before scheduled departure. Every
# feature must be known at that moment (leakage rule, audited at Gate 3).
PREDICTION_HORIZON_MIN = 60

# Predicted quantiles of arrival delay (minutes). Symmetric pairs give the
# intervals the proposal reports: 0.10/0.90 = 80%, 0.05/0.95 = 90%, 0.025/0.975 = 95%.
QUANTILES = (0.025, 0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.975)

# Rotation regimes. FROZEN on 2026-12-14, before the test set was opened
# for both studies (see docs/progress-log.md). Do not change them after a --final run.
LATE_INBOUND_MIN = 15  # inbound counts as late at >= 15 min (the usual on-time cut-off)
TIGHT_SLACK_MIN = 30  # remaining ground time below this cannot absorb the delay

# Chronological partitions by day (proposal §8). Fractions of the available days.
SPLIT_FRACTIONS = {"train": 0.60, "calib": 0.15, "valid": 0.10, "test": 0.15}

# ---- Stage 2: conformal calibration ------------------------------------------

# Pre-registered minimum calibration-set size for a rotation regime to get its own
# (Mondrian) correction. Smaller regimes fall back to the pooled correction, and
# the fallback is reported.
MIN_STRATUM_SIZE = 200

# Bootstrap over test DAYS, not rows (proposal §10).
BOOTSTRAP_REPLICATES = 1000
SEED = 1885

# ---- Stage 3: connections and decisions --------------------------------------

REFERENCE_DIR = DATA_DIR / "reference"
# Declared assumption, used for any airport not in data/reference/mct.csv. Swept
# in sensitivity analysis (MCT_SWEEP), never presented as a measured value.
DEFAULT_MCT_MIN = 45
MCT_SWEEP = (30, 45, 60, 90)
# Connections are built with scheduled slack T = gap - MCT in [0, MAX_SLACK_MIN].
MAX_SLACK_MIN = 120
# Decision simulation: cost of protecting a connection, as a share of the cost of
# missing it. Swept, because the cost matrix is the project's one assumed input.
COST_RATIOS = (0.05, 0.1, 0.2, 0.3, 0.5, 0.7)
