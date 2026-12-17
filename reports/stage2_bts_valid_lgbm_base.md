# Stage 2: conformal calibration on the VALID partition

Base model: `lgbm_base`. Calibration partition: 1,030,603 flights
(per regime: first_leg: 269,826, inbound_late_slack: 63,368, inbound_late_tight: 84,510, inbound_on_time: 612,899). Regimes below the pre-registered minimum, using the pooled correction: none.
Intervals: 95% bootstrap CIs over 73 days (1000 replicates).

## The decisive table: 90% target

| Method | Coverage | Worst-group coverage error | Mean width (min) | Worst-group error reduction vs pooled |
|---|---|---|---|---|
| LightGBM quantiles, no conformal | 88.2% [87.8, 88.6] | 8.9 pts [7.5, 10.4] (inbound_late_tight) | 112.3 [108.0, 116.6] | -0.7 pts [-0.8, -0.6] |
| Split conformal, pooled | 90.5% [90.1, 90.9] | 8.2 pts [6.8, 9.7] (inbound_late_tight) | 115.9 [111.7, 120.3] | — |
| Mondrian conformal by rotation regime | 90.5% [90.2, 90.8] | 1.8 pts [0.9, 2.7] (inbound_late_tight) | 123.2 [118.5, 128.0] | +6.4 pts [4.2, 8.8] |
| Negative control: Mondrian on permuted labels | 90.5% [90.1, 90.9] | 8.2 pts [6.8, 9.7] (inbound_late_tight) | 115.9 [111.7, 120.3] | -0.0 pts [-0.0, 0.0] |

Negative control: the reduction under permuted labels is not significantly positive, as required.

## Coverage by regime

#### 80% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 664,018 | 78.0% | 80.9% | 80.9% | 80.9% |
| first_leg | 178,987 | 75.2% | 78.5% | 80.9% | 78.5% |
| inbound_late_slack | 41,080 | 82.8% | 84.7% | 81.6% | 84.7% |
| inbound_late_tight | 57,352 | 64.7% | 65.7% | 83.1% | 65.7% |
| inbound_on_time | 386,599 | 80.7% | 83.9% | 80.5% | 83.9% |

#### 90% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 664,018 | 88.2% | 90.5% | 90.5% | 90.5% |
| first_leg | 178,987 | 86.0% | 88.4% | 90.5% | 88.4% |
| inbound_late_slack | 41,080 | 91.8% | 93.2% | 90.7% | 93.2% |
| inbound_late_tight | 57,352 | 81.1% | 81.8% | 91.8% | 81.8% |
| inbound_on_time | 386,599 | 89.9% | 92.5% | 90.3% | 92.5% |

#### 95% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 664,018 | 93.6% | 95.2% | 95.2% | 95.2% |
| first_leg | 178,987 | 92.1% | 93.7% | 95.2% | 93.7% |
| inbound_late_slack | 41,080 | 95.9% | 96.8% | 95.3% | 96.8% |
| inbound_late_tight | 57,352 | 90.5% | 90.8% | 95.5% | 90.8% |
| inbound_on_time | 386,599 | 94.5% | 96.4% | 95.1% | 96.4% |
