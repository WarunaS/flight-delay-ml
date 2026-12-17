# Stage 1 — quantile models on the validation partition

Data: 2024-01-01 to 2025-12-31 · top 40 airports · 6,672,186 completed flights (92,776 cancelled and 17,684 diverted, reported separately)

| Partition | Dates | Days | Flights |
|---|---|---|---|
| train | 2024-01-01 → 2025-03-14 | 439 | 3,990,650 |
| calib | 2025-03-15 → 2025-07-02 | 110 | 1,030,603 |
| valid | 2025-07-03 → 2025-09-13 | 73 | 664,018 |
| test | 2025-09-14 → 2025-12-31 | 109 | 986,915 |

Test partition not evaluated (opened once, at Gate 4). Delays in minutes; coverage is the share of flights whose actual delay fell inside the interval.

### naive_route_time

| group | n | mae_median | coverage_80 | coverage_90 | width_90 |
|---|---|---|---|---|---|
| ALL | 664,018 | 27.5 | 79.4% | 89.3% | 104.1 |
| first_leg | 178,987 | 30.1 | 78.0% | 87.6% | 88.4 |
| inbound_late_slack | 41,080 | 29.4 | 81.8% | 91.5% | 113.0 |
| inbound_late_tight | 57,352 | 73.5 | 54.5% | 74.8% | 121.5 |
| inbound_on_time | 386,599 | 19.3 | 83.4% | 92.0% | 107.8 |

### lgbm_base

| group | n | mae_median | coverage_80 | coverage_90 | width_90 |
|---|---|---|---|---|---|
| ALL | 664,018 | 26.7 | 78.0% | 88.2% | 112.3 |
| first_leg | 178,987 | 29.3 | 75.2% | 86.0% | 93.2 |
| inbound_late_slack | 41,080 | 27.8 | 82.8% | 91.8% | 126.7 |
| inbound_late_tight | 57,352 | 67.9 | 64.7% | 81.1% | 137.6 |
| inbound_on_time | 386,599 | 19.3 | 80.7% | 89.9% | 115.8 |

### lgbm_rotation

| group | n | mae_median | coverage_80 | coverage_90 | width_90 |
|---|---|---|---|---|---|
| ALL | 664,018 | 22.6 | 77.0% | 87.6% | 89.0 |
| first_leg | 178,987 | 28.7 | 77.7% | 88.2% | 119.4 |
| inbound_late_slack | 41,080 | 25.8 | 77.3% | 88.0% | 102.4 |
| inbound_late_tight | 57,352 | 32.8 | 76.7% | 87.4% | 123.8 |
| inbound_on_time | 386,599 | 18.0 | 76.7% | 87.3% | 68.4 |
