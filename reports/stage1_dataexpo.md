# Stage 1 — quantile models on the validation partition

Data: 2006-05-01 to 2008-04-30 · top 40 airports · 6,729,046 completed flights (136,648 cancelled and 16,229 diverted, reported separately)

| Partition | Dates | Days | Flights |
|---|---|---|---|
| train | 2006-05-01 → 2007-07-13 | 439 | 4,075,833 |
| calib | 2007-07-14 → 2007-10-31 | 110 | 1,026,737 |
| valid | 2007-11-01 → 2008-01-12 | 73 | 659,494 |
| test | 2008-01-13 → 2008-04-30 | 109 | 966,982 |

Test partition not evaluated (opened once, at Gate 4). Delays in minutes; coverage is the share of flights whose actual delay fell inside the interval.

### naive_route_time

| group | n | mae_median | coverage_80 | coverage_90 | width_90 |
|---|---|---|---|---|---|
| ALL | 659,494 | 21.6 | 76.6% | 87.2% | 90.8 |
| first_leg | 162,108 | 21.4 | 74.4% | 85.5% | 72.7 |
| inbound_late_slack | 30,690 | 22.6 | 79.0% | 89.0% | 101.9 |
| inbound_late_tight | 69,588 | 51.2 | 61.8% | 79.0% | 110.0 |
| inbound_on_time | 397,108 | 16.4 | 79.9% | 89.2% | 94.0 |

### lgbm_base

| group | n | mae_median | coverage_80 | coverage_90 | width_90 |
|---|---|---|---|---|---|
| ALL | 659,494 | 21.3 | 76.7% | 87.8% | 87.7 |
| first_leg | 162,108 | 21.3 | 74.7% | 86.4% | 72.5 |
| inbound_late_slack | 30,690 | 22.4 | 78.5% | 89.4% | 97.4 |
| inbound_late_tight | 69,588 | 51.1 | 60.2% | 78.4% | 104.5 |
| inbound_on_time | 397,108 | 16.0 | 80.2% | 90.0% | 90.2 |

### lgbm_rotation

| group | n | mae_median | coverage_80 | coverage_90 | width_90 |
|---|---|---|---|---|---|
| ALL | 659,494 | 17.8 | 76.0% | 87.3% | 70.8 |
| first_leg | 162,108 | 20.9 | 76.2% | 87.5% | 81.1 |
| inbound_late_slack | 30,690 | 21.3 | 76.9% | 87.7% | 90.1 |
| inbound_late_tight | 69,588 | 24.7 | 76.5% | 87.5% | 98.3 |
| inbound_on_time | 397,108 | 15.1 | 75.8% | 87.2% | 60.3 |
