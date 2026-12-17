# Stage 2: conformal calibration on the VALID partition

Base model: `lgbm_base`. Calibration partition: 1,026,737 flights
(per regime: first_leg: 242,586, inbound_late_slack: 42,168, inbound_late_tight: 93,980, inbound_on_time: 648,003). Regimes below the pre-registered minimum, using the pooled correction: none.
Intervals: 95% bootstrap CIs over 73 days (1000 replicates).

## The decisive table: 90% target

| Method | Coverage | Worst-group coverage error | Mean width (min) | Worst-group error reduction vs pooled |
|---|---|---|---|---|
| LightGBM quantiles, no conformal | 87.8% [87.2, 88.5] | 11.6 pts [9.5, 13.7] (inbound_late_tight) | 87.7 [86.6, 88.8] | -0.7 pts [-0.7, -0.6] |
| Split conformal, pooled | 89.3% [88.6, 90.0] | 11.0 pts [8.9, 13.1] (inbound_late_tight) | 90.0 [88.9, 91.1] | — |
| Mondrian conformal by rotation regime | 89.6% [89.0, 90.2] | 1.0 pts [0.5, 2.1] (first_leg) | 95.4 [94.0, 96.9] | +10.0 pts [7.9, 11.1] |
| Negative control: Mondrian on permuted labels | 89.3% [88.6, 90.0] | 11.0 pts [8.9, 13.1] (inbound_late_tight) | 90.0 [88.8, 91.1] | -0.0 pts [-0.0, 0.0] |

Negative control: the reduction under permuted labels is not significantly positive, as required.

## Coverage by regime

#### 80% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 659,494 | 76.7% | 79.0% | 79.6% | 79.0% |
| first_leg | 162,108 | 74.7% | 77.2% | 78.8% | 77.2% |
| inbound_late_slack | 30,690 | 78.5% | 80.3% | 79.1% | 80.4% |
| inbound_late_tight | 69,588 | 60.2% | 61.4% | 79.1% | 61.4% |
| inbound_on_time | 397,108 | 80.2% | 82.7% | 80.0% | 82.7% |

#### 90% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 659,494 | 87.8% | 89.3% | 89.6% | 89.3% |
| first_leg | 162,108 | 86.4% | 87.8% | 89.0% | 87.8% |
| inbound_late_slack | 30,690 | 89.4% | 90.4% | 89.6% | 90.4% |
| inbound_late_tight | 69,588 | 78.4% | 79.0% | 89.5% | 79.0% |
| inbound_on_time | 397,108 | 90.0% | 91.6% | 89.9% | 91.6% |

#### 95% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 659,494 | 93.6% | 94.6% | 94.8% | 94.6% |
| first_leg | 162,108 | 92.5% | 93.5% | 94.4% | 93.5% |
| inbound_late_slack | 30,690 | 94.7% | 95.5% | 94.9% | 95.5% |
| inbound_late_tight | 69,588 | 89.0% | 89.4% | 94.5% | 89.4% |
| inbound_on_time | 397,108 | 94.7% | 95.8% | 94.9% | 95.8% |
