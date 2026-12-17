# Stage 2: conformal calibration on the VALID partition
> **SYNTHETIC DATA: pipeline check only. These numbers mean nothing.**


Base model: `lgbm_rotation`. Calibration partition: 4,500 flights
(per regime: first_leg: 1,329, inbound_late_slack: 286, inbound_late_tight: 250, inbound_on_time: 2,635). Regimes below the pre-registered minimum, using the pooled correction: none.
Intervals: 95% bootstrap CIs over 6 days (1000 replicates).

## The decisive table: 90% target

| Method | Coverage | Worst-group coverage error | Mean width (min) | Worst-group error reduction vs pooled |
|---|---|---|---|---|
| LightGBM quantiles, no conformal | 88.4% [82.4, 93.8] | 10.0 pts [2.7, 27.1] (inbound_late_slack) | 49.3 [47.2, 51.5] | -1.5 pts [-3.3, 0.4] |
| Split conformal, pooled | 89.6% [83.8, 94.8] | 8.5 pts [2.7, 24.1] (inbound_late_slack) | 50.4 [48.4, 52.6] | — |
| Mondrian conformal by rotation regime | 89.1% [83.6, 94.1] | 4.1 pts [2.3, 18.6] (inbound_late_slack) | 50.6 [48.4, 52.9] | +4.4 pts [-0.8, 7.9] |
| Negative control: Mondrian on permuted labels | 89.4% [83.4, 94.6] | 8.5 pts [2.8, 24.1] (inbound_late_slack) | 50.5 [48.4, 52.7] | +0.0 pts [-0.2, 0.0] |

Negative control: the reduction under permuted labels is not significantly positive, as required.

## Coverage by regime

#### 80% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 2,978 | 79.0% | 79.2% | 78.9% | 79.1% |
| first_leg | 885 | 75.7% | 75.9% | 73.1% | 75.6% |
| inbound_late_slack | 205 | 72.7% | 72.7% | 76.1% | 73.2% |
| inbound_late_tight | 174 | 73.0% | 73.0% | 75.3% | 73.0% |
| inbound_on_time | 1,714 | 82.0% | 82.4% | 82.7% | 82.2% |

#### 90% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 2,978 | 88.4% | 89.6% | 89.1% | 89.4% |
| first_leg | 885 | 87.2% | 89.3% | 86.6% | 88.6% |
| inbound_late_slack | 205 | 80.0% | 81.5% | 85.9% | 81.5% |
| inbound_late_tight | 174 | 85.6% | 85.6% | 86.2% | 85.6% |
| inbound_on_time | 1,714 | 90.4% | 91.1% | 91.1% | 91.1% |

#### 95% target

| Regime | n | uncalibrated | pooled | mondrian | mondrian_permuted |
|---|---|---|---|---|---|
| ALL | 2,978 | 93.8% | 94.9% | 95.6% | 95.0% |
| first_leg | 885 | 93.4% | 94.5% | 93.9% | 94.6% |
| inbound_late_slack | 205 | 84.9% | 86.3% | 95.1% | 87.8% |
| inbound_late_tight | 174 | 90.8% | 91.4% | 96.0% | 91.4% |
| inbound_on_time | 1,714 | 95.3% | 96.6% | 96.4% | 96.5% |
