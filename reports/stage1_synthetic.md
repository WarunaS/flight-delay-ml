# Stage 1 — quantile models on the validation partition
> **SYNTHETIC DATA — pipeline smoke test only. These numbers mean nothing.**


Data: 2025-01-01 to 2025-03-01 · top 40 airports · 29,715 completed flights (320 cancelled and 53 diverted, reported separately)

| Partition | Dates | Days | Flights |
|---|---|---|---|
| train | 2025-01-01 → 2025-02-05 | 36 | 17,771 |
| calib | 2025-02-06 → 2025-02-14 | 9 | 4,500 |
| valid | 2025-02-15 → 2025-02-20 | 6 | 2,978 |
| test | 2025-02-21 → 2025-03-01 | 9 | 4,466 |

Test partition not evaluated (opened once, at Gate 4). Delays in minutes; coverage is the share of flights whose actual delay fell inside the interval.

### naive_route_time

| group | n | mae_median | coverage_80 | coverage_90 | width_90 |
|---|---|---|---|---|---|
| ALL | 2,978 | 11.8 | 79.5% | 88.8% | 49.7 |
| first_leg | 885 | 11.8 | 75.1% | 86.8% | 48.3 |
| inbound_late_slack | 205 | 17.5 | 72.7% | 81.5% | 51.2 |
| inbound_late_tight | 174 | 21.9 | 65.5% | 77.0% | 50.8 |
| inbound_on_time | 1,714 | 10.1 | 84.0% | 91.9% | 50.0 |

### lgbm_base

| group | n | mae_median | coverage_80 | coverage_90 | width_90 |
|---|---|---|---|---|---|
| ALL | 2,978 | 11.7 | 79.0% | 88.8% | 49.9 |
| first_leg | 885 | 11.7 | 76.0% | 88.1% | 50.0 |
| inbound_late_slack | 205 | 17.3 | 73.7% | 80.0% | 49.9 |
| inbound_late_tight | 174 | 21.7 | 66.7% | 76.4% | 49.9 |
| inbound_on_time | 1,714 | 10.0 | 82.4% | 91.4% | 49.8 |

### lgbm_rotation

| group | n | mae_median | coverage_80 | coverage_90 | width_90 |
|---|---|---|---|---|---|
| ALL | 2,978 | 11.1 | 79.0% | 88.4% | 49.3 |
| first_leg | 885 | 11.7 | 75.7% | 87.2% | 50.3 |
| inbound_late_slack | 205 | 15.3 | 72.7% | 80.0% | 53.3 |
| inbound_late_tight | 174 | 14.1 | 73.0% | 85.6% | 56.6 |
| inbound_on_time | 1,714 | 10.0 | 82.0% | 90.4% | 47.5 |
