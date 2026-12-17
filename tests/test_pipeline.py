import pandas as pd
import pytest

from flightdelay.gate1 import compute_stats
from flightdelay.ingest import hhmm_to_minutes, normalise
from flightdelay.rotation import build_rotations


def leg(tail, fn, origin, dest, dep, arr, elapsed, arr_delay=0, date="2025-01-15", cancelled=0, diverted=0):
    return {
        "FlightDate": date,
        "Reporting_Airline": "XX",
        "Flight_Number_Reporting_Airline": str(fn),
        "Tail_Number": tail,
        "Origin": origin,
        "Dest": dest,
        "CRSDepTime": dep,
        "CRSArrTime": arr,
        "CRSElapsedTime": str(elapsed),
        "DepDelay": "0",
        "ArrDelay": "" if arr_delay is None else str(arr_delay),
        "Cancelled": str(cancelled),
        "Diverted": str(diverted),
        "Distance": "500",
    }


def run(rows):
    return build_rotations(normalise(pd.DataFrame(rows))).set_index("flight_number")


def test_hhmm_parsing_including_2400():
    assert hhmm_to_minutes(pd.Series(["0545", "545", "2400", "0000"])).tolist() == [345, 345, 1440, 0]


def test_arrival_date_uses_elapsed_time_across_time_zones():
    rows = [
        # Westbound overnight: 23:00 local (ET) + 330 min, arrives 01:30 local (PT) next day.
        leg("N1", 1, "JFK", "LAX", "2300", "0130", 330),
        # Eastbound red-eye: 22:00 PT + 330 min, arrives 06:30 ET next day.
        leg("N2", 2, "LAX", "JFK", "2200", "0630", 330),
        # Same-day westbound where the arrival clock time is earlier than departure.
        leg("N3", 3, "ORD", "DEN", "0900", "0830", 150),
    ]
    flights = normalise(pd.DataFrame(rows)).set_index("flight_number")
    assert flights.loc["1", "sched_arr"] == pd.Timestamp("2025-01-16 01:30")
    assert flights.loc["2", "sched_arr"] == pd.Timestamp("2025-01-16 06:30")
    assert flights.loc["3", "sched_arr"] == pd.Timestamp("2025-01-15 08:30")


def test_rotation_links_legs_and_computes_slack():
    flights = run([
        leg("N142XY", 1, "YVR", "YYC", "0600", "0830", 90, arr_delay=0),
        leg("N142XY", 2, "YYC", "YYZ", "0905", "1430", 205, arr_delay=40),
        leg("N142XY", 3, "YYZ", "YUL", "1505", "1620", 75),
    ])
    assert flights["rotation_depth"].tolist() == [1, 2, 3]
    assert flights["has_inbound"].tolist() == [False, True, True]
    third = flights.loc["3"]
    assert third["inbound_arr_delay_min"] == 40
    assert third["sched_turnaround_min"] == 35
    assert third["turnaround_slack_min"] == -5  # 35-min turn cannot absorb a 40-min delay


def test_break_in_continuity_starts_new_rotation():
    flights = run([
        leg("N1", 1, "AAA", "BBB", "0600", "0700", 60),
        leg("N1", 2, "CCC", "DDD", "0800", "0900", 60),  # aircraft "teleported": missing leg
    ])
    assert not flights.loc["2", "has_inbound"]
    assert flights.loc["2", "rotation_depth"] == 1
    assert not flights.loc["2", "chk_pair_continuous"]


def test_overnight_gap_starts_new_rotation():
    flights = run([
        leg("N1", 1, "AAA", "BBB", "2100", "2200", 60, date="2025-01-15"),
        leg("N1", 2, "BBB", "CCC", "0600", "0700", 60, date="2025-01-16"),  # 8 h overnight stop
    ])
    assert not flights.loc["2", "has_inbound"]
    assert flights.loc["2", "rotation_depth"] == 1


def test_cancelled_legs_are_skipped_and_kept():
    flights = run([
        leg("N1", 1, "AAA", "BBB", "0600", "0700", 60),
        leg("N1", 2, "BBB", "CCC", "0800", "0900", 60, arr_delay=None, cancelled=1),
        leg("N1", 3, "BBB", "DDD", "1000", "1100", 60),
    ])
    assert flights.loc["2", "status"] == "cancelled"
    assert pd.isna(flights.loc["2", "rotation_depth"])
    assert flights.loc["3", "inbound_flight_id"].startswith("XX1_")


def test_diverted_inbound_links_but_has_no_delay():
    flights = run([
        leg("N1", 1, "AAA", "BBB", "0600", "0700", 60, arr_delay=None, diverted=1),
        leg("N1", 2, "BBB", "CCC", "0800", "0900", 60),
    ])
    assert flights.loc["2", "inbound_status"] == "diverted"
    assert pd.isna(flights.loc["2", "turnaround_slack_min"])


def test_gate1_stats():
    flights = run([
        leg("N1", 1, "AAA", "BBB", "0600", "0700", 60),
        leg("N1", 2, "BBB", "CCC", "0800", "0900", 60),
        leg("N1", 3, "DDD", "EEE", "1000", "1100", 60),  # continuity break
        leg(None, 4, "AAA", "BBB", "0600", "0700", 60),  # no tail
    ])
    stats = compute_stats(flights.reset_index())
    assert stats["tail_coverage"] == pytest.approx(3 / 4)
    assert stats["continuity"] == pytest.approx(1 / 2)
    assert stats["inbound_match_rate"] == pytest.approx(1 / 3)
    assert stats["passed"] is False


def test_reads_the_transtats_download_page_format(tmp_path):
    from flightdelay.ingest import DOWNLOAD_PAGE_COLUMNS, read_month_raw, write_raw_zip

    prezip = pd.DataFrame([leg("N1", 1, "AAA", "BBB", "0600", "0700", 60, arr_delay=12)])
    page = prezip.rename(columns={v: k for k, v in DOWNLOAD_PAGE_COLUMNS.items()})
    page["FL_DATE"] = "1/15/2025 12:00:00 AM"
    page["YEAR"] = "2025"  # extra columns the page adds are ignored
    path = tmp_path / "T_ONTIME_REPORTING.zip"
    write_raw_zip(page, path)

    raw = read_month_raw(path)
    assert raw.loc[0, "FlightDate"] == "2025-01-15"
    assert raw.loc[0, "Tail_Number"] == "N1"
    flights = normalise(raw)
    assert flights.loc[0, "sched_arr"] == pd.Timestamp("2025-01-15 07:00")
    assert flights.loc[0, "arr_delay_min"] == 12

    page.to_csv(tmp_path / "month.csv", index=False)
    assert len(read_month_raw(tmp_path / "month.csv")) == 1
