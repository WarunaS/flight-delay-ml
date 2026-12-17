# Stage 2: conformal calibration on the TEST partition

Base model: `lgbm_base`. Calibration partition: 1,026,737 flights
(per regime: first_leg: 242,586, inbound_late_slack: 42,168, inbound_late_tight: 93,980, inbound_on_time: 648,003). Regimes below the pre-registered minimum, using the pooled correction: none.
Intervals: 95% bootstrap CIs over 109 days (1000 replicates).

## The decisive table: 90% target

| Method | Coverage | Worst-group coverage error | Mean width (min) | Worst-group error reduction vs pooled |
|---|---|---|---|---|
| LightGBM quantiles, no conformal | 87.3% [86.7, 87.7] | 11.8 pts [9.9, 13.6] (inbound_late_tight) | 87.7 [87.0, 88.3] | -0.6 pts [-0.7, -0.6] |
| Split conformal, pooled | 88.8% [88.3, 89.3] | 11.1 pts [9.3, 13.0] (inbound_late_tight) | 90.0 [89.3, 90.6] | — |
| Mondrian conformal by rotation regime | 89.0% [88.5, 89.3] | 1.3 pts [0.8, 2.6] (inbound_late_slack) | 95.0 [94.1, 95.8] | +9.9 pts [8.3, 10.6] |
| Negative control: Mondrian on permuted labels | 88.8% [88.3, 89.3] | 11.1 pts [9.3, 13.0] (inbound_late_tight) | 90.0 [89.3, 90.6] | +0.0 pts [0.0, 0.0] |

Negative control: the reduction under permuted labels is significantly positive: the grouping may not be what drives the result. Investigate before claiming H3.

## Coverage by regime

#### 80% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 966,982 | 76.1% | 78.6% | 78.8% | 78.6% |
| first_leg | 239,381 | 74.6% | 77.2% | 78.7% | 77.2% |
| inbound_late_slack | 41,645 | 77.4% | 79.3% | 78.1% | 79.3% |
| inbound_late_tight | 95,618 | 60.8% | 62.0% | 78.8% | 62.0% |
| inbound_on_time | 590,338 | 79.1% | 81.7% | 79.0% | 81.7% |

#### 90% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 966,982 | 87.3% | 88.8% | 89.0% | 88.8% |
| first_leg | 239,381 | 86.2% | 87.7% | 89.0% | 87.7% |
| inbound_late_slack | 41,645 | 88.4% | 89.7% | 88.7% | 89.7% |
| inbound_late_tight | 95,618 | 78.2% | 78.9% | 88.8% | 78.9% |
| inbound_on_time | 590,338 | 89.1% | 90.8% | 89.0% | 90.8% |

#### 95% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 966,982 | 93.1% | 94.2% | 94.3% | 94.2% |
| first_leg | 239,381 | 92.3% | 93.3% | 94.3% | 93.3% |
| inbound_late_slack | 41,645 | 94.0% | 94.9% | 94.2% | 94.9% |
| inbound_late_tight | 95,618 | 88.7% | 89.0% | 94.1% | 89.0% |
| inbound_on_time | 590,338 | 94.1% | 95.3% | 94.4% | 95.3% |
