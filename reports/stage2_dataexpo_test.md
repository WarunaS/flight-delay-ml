# Stage 2: conformal calibration on the TEST partition

Base model: `lgbm_rotation`. Calibration partition: 1,026,737 flights
(per regime: first_leg: 242,586, inbound_late_slack: 42,168, inbound_late_tight: 93,980, inbound_on_time: 648,003). Regimes below the pre-registered minimum, using the pooled correction: none.
Intervals: 95% bootstrap CIs over 109 days (1000 replicates).

## The decisive table: 90% target

| Method | Coverage | Worst-group coverage error | Mean width (min) | Worst-group error reduction vs pooled |
|---|---|---|---|---|
| LightGBM quantiles, no conformal | 86.8% [86.3, 87.2] | 3.4 pts [3.0, 4.2] (inbound_on_time) | 70.3 [69.5, 71.0] | -1.7 pts [-2.2, -1.6] |
| Split conformal, pooled | 89.1% [88.6, 89.5] | 1.7 pts [1.1, 2.5] (inbound_late_tight) | 73.5 [72.8, 74.2] | — |
| Mondrian conformal by rotation regime | 89.1% [88.6, 89.6] | 1.0 pts [0.6, 1.7] (inbound_on_time) | 73.6 [72.8, 74.4] | +0.7 pts [0.2, 1.0] |
| Negative control: Mondrian on permuted labels | 89.1% [88.6, 89.6] | 1.7 pts [1.1, 2.5] (inbound_late_tight) | 73.5 [72.8, 74.2] | -0.0 pts [-0.0, 0.0] |

Negative control: the reduction under permuted labels is not significantly positive, as required.

## Coverage by regime

#### 80% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 966,982 | 75.5% | 78.7% | 78.8% | 78.7% |
| first_leg | 239,381 | 76.3% | 79.3% | 79.2% | 79.3% |
| inbound_late_slack | 41,645 | 75.9% | 78.3% | 78.4% | 78.3% |
| inbound_late_tight | 95,618 | 75.7% | 77.8% | 78.9% | 77.8% |
| inbound_on_time | 590,338 | 75.2% | 78.7% | 78.6% | 78.7% |

#### 90% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 966,982 | 86.8% | 89.1% | 89.1% | 89.1% |
| first_leg | 239,381 | 87.5% | 89.6% | 89.5% | 89.6% |
| inbound_late_slack | 41,645 | 86.7% | 88.8% | 89.1% | 88.8% |
| inbound_late_tight | 95,618 | 86.6% | 88.3% | 89.2% | 88.3% |
| inbound_on_time | 590,338 | 86.6% | 89.1% | 89.0% | 89.1% |

#### 95% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 966,982 | 92.8% | 94.3% | 94.4% | 94.3% |
| first_leg | 239,381 | 93.1% | 94.5% | 94.4% | 94.5% |
| inbound_late_slack | 41,645 | 92.5% | 94.0% | 94.4% | 94.0% |
| inbound_late_tight | 95,618 | 92.6% | 93.7% | 94.6% | 93.7% |
| inbound_on_time | 590,338 | 92.8% | 94.4% | 94.3% | 94.4% |
