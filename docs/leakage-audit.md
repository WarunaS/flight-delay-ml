# Leakage audit (Gate 3)

**Status: checked against the code on 2026-12-14** (`features.py`, `rotation.py`, `dataset.py`). Every row below matches what the code does. Awaiting the author's sign-off, before the test set is opened.

## The rule

Every feature must be known at the **prediction time**: scheduled departure minus `PREDICTION_HORIZON_MIN` (60 min).

The audit is enforced in code:
- `tests/test_stage1.py::test_no_forbidden_column_is_a_feature` checks that no column in `FORBIDDEN` is in `FEATURES_ALL`.
- `tests/test_stage1.py::test_inbound_not_departed_uses_a_lower_bound_not_the_future` checks the inbound features below.

## Features

| Feature | Source | Known at prediction time because | Verdict |
|---|---|---|---|
| `carrier`, `origin`, `dest`, `route` | Schedule | Published before the day | OK |
| `month`, `day_of_week`, `dep_hour`, `arr_hour` | Scheduled times | Published before the day | OK |
| `distance_mi`, `crs_elapsed_min` | Schedule | Published before the day | OK |
| `origin_hour_departures`, `dest_hour_arrivals` | Count of scheduled flights in the hour | Schedules are published in advance. Counts use **scheduled**, not operated, flights, so cancellations do not leak in. | OK |
| `has_inbound_f`, `rotation_depth_f`, `sched_turnaround_min` | Tail-number chain over scheduled times | Uses the aircraft assignment and scheduled times only | OK, with a caveat (below) |
| `inbound_departed` | Inbound actual departure ≤ prediction time | Observable in real time | OK |
| `inbound_dep_delay_obs` | Actual departure delay if departed; otherwise `max(0, prediction time − scheduled departure)` | The lower bound uses only the clock and the schedule | OK |
| `inbound_landed` | Inbound actual arrival ≤ prediction time | Observable in real time | OK |
| `inbound_delay_obs` | Actual arrival delay if landed; else departure delay if departed; else lower bound | Each branch uses only information available at that moment | OK |
| `turnaround_slack_obs` | `sched_turnaround_min − inbound_delay_obs` | Derived from the rows above | OK |

## Never features (`FORBIDDEN`)

- `arr_delay_min` (the target)
- `dep_delay_min` (own departure delay, known only after the prediction time)
- `inbound_dep_delay_min` and `inbound_arr_delay_min` (raw inbound outcomes; only the `*_obs` versions above are allowed)
- `turnaround_slack_min`
- `status`, `cancelled`, `diverted`

## Caveats to discuss in the report

1. **Tail assignment.** BTS records the tail that actually flew. Airlines sometimes swap aircraft on the day. At 60 min before departure the assignment is usually fixed, but a late swap would be known only afterwards. Small risk; say so in the Limitations.
2. **Cancelled and diverted flights** are left out of the regression set: selection on the outcome. They are reported as their own regime with counts, never imputed.
3. **The split is by whole days, in time order.** Days do not straddle partitions, so same-day weather and same-day aircraft do not leak between train and evaluation (`tests/test_stage1.py::test_split_is_chronological_and_by_whole_days`).
4. **The calibration partition** is used only for conformal corrections. The base models never see it: early stopping uses validation.
5. **The test partition** is opened only with `--final`. Each opening is logged in `reports/test_openings_<data>.json`.
6. **Cancelled legs are skipped when chaining a tail** (`rotation.py`: only non-cancelled legs are chainable). Whether a leg will be cancelled is not always known 60 min before the next departure, so the chain uses a little hindsight. Small effect: cancellations are about 2% of flights. Say so in the Limitations.
7. **Hourly traffic counts** are computed on all scheduled flights, cancelled ones included, before cancelled and diverted flights are removed (`dataset.py`). This confirms the table row above.

## Sign-off

- [x] Reviewed by me, date: 2026-12-14
- [x] Sent to the supervisor by email (written update, no meeting), date: 2026-12-14
