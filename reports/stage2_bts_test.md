# Stage 2: conformal calibration on the TEST partition

Base model: `lgbm_rotation`. Calibration partition: 1,030,603 flights
(per regime: first_leg: 269,826, inbound_late_slack: 63,368, inbound_late_tight: 84,510, inbound_on_time: 612,899). Regimes below the pre-registered minimum, using the pooled correction: none.
Intervals: 95% bootstrap CIs over 109 days (1000 replicates).

## The decisive table: 90% target

| Method | Coverage | Worst-group coverage error | Mean width (min) | Worst-group error reduction vs pooled |
|---|---|---|---|---|
| LightGBM quantiles, no conformal | 86.0% [85.4, 86.6] | 4.6 pts [3.9, 5.6] (inbound_late_tight) | 69.0 [67.6, 70.4] | -2.0 pts [-2.3, -1.8] |
| Split conformal, pooled | 88.8% [88.2, 89.4] | 2.7 pts [1.7, 3.6] (inbound_late_tight) | 73.4 [72.0, 74.8] | — |
| Mondrian conformal by rotation regime | 88.8% [88.2, 89.3] | 1.8 pts [1.0, 2.7] (inbound_late_slack) | 73.5 [72.1, 74.9] | +0.9 pts [0.5, 1.3] |
| Negative control: Mondrian on permuted labels | 88.8% [88.2, 89.4] | 2.7 pts [1.8, 3.6] (inbound_late_tight) | 73.4 [72.0, 74.8] | -0.0 pts [-0.0, 0.0] |

Negative control: the reduction under permuted labels is not significantly positive, as required.

## Coverage by regime

#### 80% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 986,915 | 74.8% | 78.3% | 78.3% | 78.3% |
| first_leg | 269,604 | 75.9% | 79.2% | 78.7% | 79.2% |
| inbound_late_slack | 54,426 | 73.9% | 76.8% | 77.4% | 76.8% |
| inbound_late_tight | 79,412 | 74.3% | 76.6% | 78.6% | 76.6% |
| inbound_on_time | 583,473 | 74.5% | 78.3% | 78.2% | 78.3% |

#### 90% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 986,915 | 86.0% | 88.8% | 88.8% | 88.8% |
| first_leg | 269,604 | 86.9% | 89.5% | 89.1% | 89.5% |
| inbound_late_slack | 54,426 | 85.8% | 88.2% | 88.2% | 88.2% |
| inbound_late_tight | 79,412 | 85.4% | 87.3% | 89.0% | 87.3% |
| inbound_on_time | 583,473 | 85.7% | 88.7% | 88.7% | 88.7% |

#### 95% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 986,915 | 92.4% | 94.2% | 94.2% | 94.2% |
| first_leg | 269,604 | 93.0% | 94.7% | 94.5% | 94.7% |
| inbound_late_slack | 54,426 | 92.4% | 94.0% | 93.8% | 94.1% |
| inbound_late_tight | 79,412 | 92.0% | 93.3% | 94.2% | 93.3% |
| inbound_on_time | 583,473 | 92.1% | 94.1% | 94.1% | 94.1% |
