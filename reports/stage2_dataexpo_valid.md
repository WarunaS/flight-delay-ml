# Stage 2: conformal calibration on the VALID partition

Base model: `lgbm_rotation`. Calibration partition: 1,026,737 flights
(per regime: first_leg: 242,586, inbound_late_slack: 42,168, inbound_late_tight: 93,980, inbound_on_time: 648,003). Regimes below the pre-registered minimum, using the pooled correction: none.
Intervals: 95% bootstrap CIs over 73 days (1000 replicates).

## The decisive table: 90% target

| Method | Coverage | Worst-group coverage error | Mean width (min) | Worst-group error reduction vs pooled |
|---|---|---|---|---|
| LightGBM quantiles, no conformal | 87.3% [86.7, 87.9] | 2.8 pts [2.2, 3.6] (inbound_on_time) | 70.8 [69.8, 71.9] | -1.7 pts [-2.4, -1.4] |
| Split conformal, pooled | 89.5% [88.9, 90.1] | 1.1 pts [0.4, 2.0] (inbound_late_tight) | 74.0 [73.0, 75.1] | — |
| Mondrian conformal by rotation regime | 89.5% [88.9, 90.1] | 0.5 pts [0.2, 1.3] (first_leg) | 74.2 [73.1, 75.3] | +0.6 pts [-0.3, 1.1] |
| Negative control: Mondrian on permuted labels | 89.5% [88.9, 90.1] | 1.1 pts [0.4, 2.0] (inbound_late_tight) | 74.0 [73.0, 75.1] | -0.0 pts [-0.0, 0.0] |

Negative control: the reduction under permuted labels is not significantly positive, as required.

## Coverage by regime

#### 80% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 659,494 | 76.0% | 79.1% | 79.2% | 79.1% |
| first_leg | 162,108 | 76.2% | 79.2% | 79.1% | 79.2% |
| inbound_late_slack | 30,690 | 76.9% | 79.2% | 79.3% | 79.2% |
| inbound_late_tight | 69,588 | 76.5% | 78.6% | 79.7% | 78.6% |
| inbound_on_time | 397,108 | 75.8% | 79.2% | 79.1% | 79.2% |

#### 90% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 659,494 | 87.3% | 89.5% | 89.5% | 89.5% |
| first_leg | 162,108 | 87.5% | 89.5% | 89.5% | 89.5% |
| inbound_late_slack | 30,690 | 87.7% | 89.5% | 89.7% | 89.5% |
| inbound_late_tight | 69,588 | 87.5% | 88.9% | 89.9% | 88.9% |
| inbound_on_time | 397,108 | 87.2% | 89.6% | 89.5% | 89.6% |

#### 95% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 659,494 | 93.3% | 94.7% | 94.7% | 94.7% |
| first_leg | 162,108 | 93.5% | 94.7% | 94.6% | 94.7% |
| inbound_late_slack | 30,690 | 93.2% | 94.5% | 94.9% | 94.5% |
| inbound_late_tight | 69,588 | 93.2% | 94.2% | 95.1% | 94.2% |
| inbound_on_time | 397,108 | 93.3% | 94.8% | 94.7% | 94.8% |
