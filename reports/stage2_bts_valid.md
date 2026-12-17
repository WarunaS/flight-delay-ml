# Stage 2: conformal calibration on the VALID partition

Base model: `lgbm_rotation`. Calibration partition: 1,030,603 flights
(per regime: first_leg: 269,826, inbound_late_slack: 63,368, inbound_late_tight: 84,510, inbound_on_time: 612,899). Regimes below the pre-registered minimum, using the pooled correction: none.
Intervals: 95% bootstrap CIs over 73 days (1000 replicates).

## The decisive table: 90% target

| Method | Coverage | Worst-group coverage error | Mean width (min) | Worst-group error reduction vs pooled |
|---|---|---|---|---|
| LightGBM quantiles, no conformal | 87.6% [87.2, 88.0] | 2.7 pts [2.3, 3.3] (inbound_on_time) | 89.0 [86.2, 91.8] | -1.5 pts [-2.1, -0.9] |
| Split conformal, pooled | 90.5% [90.0, 90.8] | 1.1 pts [0.9, 1.5] (first_leg) | 93.4 [90.6, 96.1] | — |
| Mondrian conformal by rotation regime | 90.5% [90.0, 90.8] | 0.8 pts [0.5, 1.4] (inbound_late_tight) | 93.5 [90.7, 96.3] | +0.3 pts [-0.3, 0.8] |
| Negative control: Mondrian on permuted labels | 90.4% [90.0, 90.8] | 1.2 pts [0.9, 1.5] (first_leg) | 93.4 [90.6, 96.1] | -0.0 pts [-0.0, 0.0] |

Negative control: the reduction under permuted labels is not significantly positive, as required.

## Coverage by regime

#### 80% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 664,018 | 77.0% | 80.6% | 80.6% | 80.6% |
| first_leg | 178,987 | 77.7% | 81.4% | 80.8% | 81.4% |
| inbound_late_slack | 41,080 | 77.3% | 80.3% | 80.9% | 80.3% |
| inbound_late_tight | 57,352 | 76.7% | 79.0% | 80.9% | 79.0% |
| inbound_on_time | 386,599 | 76.7% | 80.5% | 80.4% | 80.5% |

#### 90% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 664,018 | 87.6% | 90.5% | 90.5% | 90.4% |
| first_leg | 178,987 | 88.2% | 91.1% | 90.7% | 91.2% |
| inbound_late_slack | 41,080 | 88.0% | 90.3% | 90.4% | 90.4% |
| inbound_late_tight | 57,352 | 87.4% | 89.3% | 90.8% | 89.3% |
| inbound_on_time | 386,599 | 87.3% | 90.3% | 90.3% | 90.3% |

#### 95% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 664,018 | 93.3% | 95.2% | 95.2% | 95.2% |
| first_leg | 178,987 | 93.8% | 95.7% | 95.5% | 95.7% |
| inbound_late_slack | 41,080 | 93.7% | 95.3% | 95.1% | 95.3% |
| inbound_late_tight | 57,352 | 93.5% | 94.7% | 95.5% | 94.7% |
| inbound_on_time | 386,599 | 93.0% | 95.0% | 95.0% | 95.0% |
