# Stage 2: conformal calibration on the TEST partition

Base model: `lgbm_base`. Calibration partition: 1,030,603 flights
(per regime: first_leg: 269,826, inbound_late_slack: 63,368, inbound_late_tight: 84,510, inbound_on_time: 612,899). Regimes below the pre-registered minimum, using the pooled correction: none.
Intervals: 95% bootstrap CIs over 109 days (1000 replicates).

## The decisive table: 90% target

| Method | Coverage | Worst-group coverage error | Mean width (min) | Worst-group error reduction vs pooled |
|---|---|---|---|---|
| LightGBM quantiles, no conformal | 86.4% [85.6, 87.1] | 23.5 pts [21.3, 25.9] (inbound_late_tight) | 81.4 [79.5, 83.4] | -1.1 pts [-1.2, -1.0] |
| Split conformal, pooled | 88.5% [87.7, 89.2] | 22.4 pts [20.1, 24.8] (inbound_late_tight) | 85.0 [83.1, 87.0] | — |
| Mondrian conformal by rotation regime | 89.2% [88.6, 89.8] | 4.4 pts [2.8, 6.1] (inbound_late_tight) | 91.8 [89.4, 94.2] | +18.0 pts [17.0, 19.0] |
| Negative control: Mondrian on permuted labels | 88.5% [87.7, 89.2] | 22.4 pts [20.1, 24.8] (inbound_late_tight) | 85.0 [83.1, 87.0] | +0.0 pts [-0.0, 0.0] |

Negative control: the reduction under permuted labels is not significantly positive, as required.

## Coverage by regime

#### 80% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 986,915 | 75.1% | 78.0% | 78.8% | 78.0% |
| first_leg | 269,604 | 73.0% | 76.0% | 78.3% | 76.0% |
| inbound_late_slack | 54,426 | 76.2% | 78.4% | 74.9% | 78.4% |
| inbound_late_tight | 79,412 | 45.1% | 46.4% | 74.2% | 46.4% |
| inbound_on_time | 583,473 | 80.1% | 83.1% | 80.0% | 83.1% |

#### 90% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 986,915 | 86.4% | 88.5% | 89.2% | 88.5% |
| first_leg | 269,604 | 84.1% | 86.4% | 88.4% | 86.4% |
| inbound_late_slack | 54,426 | 88.5% | 89.9% | 87.5% | 89.9% |
| inbound_late_tight | 79,412 | 66.5% | 67.6% | 85.6% | 67.6% |
| inbound_on_time | 583,473 | 89.9% | 92.2% | 90.3% | 92.2% |

#### 95% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 986,915 | 92.5% | 93.9% | 94.4% | 93.9% |
| first_leg | 269,604 | 90.7% | 92.2% | 93.7% | 92.2% |
| inbound_late_slack | 54,426 | 94.2% | 95.2% | 93.7% | 95.2% |
| inbound_late_tight | 79,412 | 81.2% | 82.0% | 92.1% | 82.0% |
| inbound_on_time | 583,473 | 94.7% | 96.3% | 95.1% | 96.3% |
