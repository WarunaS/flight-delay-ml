# Stage 3: connection risk and decisions on the VALID partition
> **SYNTHETIC DATA: pipeline check only. These numbers mean nothing.**


2,272 constructed same-carrier connections; observed timing-failure rate 10.7%. MCT: data/reference/mct.csv where listed, otherwise the declared default of 45 min.

## Reliability of p = 1 − F(T)

| Method | Brier (lower is better) | Expected calibration error |
|---|---|---|
| uncalibrated | 0.0742 | 0.0230 |
| pooled | 0.0743 | 0.0226 |
| mondrian | 0.0742 | 0.0233 |

Brier by rotation regime of the arriving flight:

| Regime | uncalibrated | pooled | mondrian |
|---|---|---|---|
| first_leg | 0.0662 | 0.0662 | 0.0661 |
| inbound_late_slack | 0.1243 | 0.1244 | 0.1240 |
| inbound_late_tight | 0.1738 | 0.1736 | 0.1730 |
| inbound_on_time | 0.0645 | 0.0645 | 0.0646 |

Reliability curve (Mondrian): predicted vs observed miss rate per bin

| Bin | n | Mean p | Observed |
|---|---|---|---|
| 0.0-0.1 | 1,505 | 0.038 | 0.029 |
| 0.1-0.2 | 264 | 0.151 | 0.095 |
| 0.2-0.3 | 198 | 0.237 | 0.212 |
| 0.3-0.4 | 118 | 0.356 | 0.347 |
| 0.4-0.5 | 94 | 0.455 | 0.394 |
| 0.5-0.6 | 58 | 0.547 | 0.638 |
| 0.6-0.7 | 25 | 0.638 | 0.440 |
| 0.7-0.8 | 2 | 0.732 | 1.000 |
| 0.8-0.9 | 8 | 0.848 | 0.750 |

## Decision simulation (H4): expected cost per connection, miss cost = 1

Assumed costs, swept. 'Calibrated' protects when p > cost ratio; 'point' protects when the median predicted delay exceeds the slack.

| Cost ratio | Calibrated (Mondrian) | Calibrated (pooled) | Point estimate | Never | Always |
|---|---|---|---|---|---|
| 0.05 | 0.0332 | 0.0337 | 0.0848 | 0.1074 | 0.0500 |
| 0.1 | 0.0527 | 0.0531 | 0.0868 | 0.1074 | 0.1000 |
| 0.2 | 0.0742 | 0.0746 | 0.0909 | 0.1074 | 0.2000 |
| 0.3 | 0.0887 | 0.0887 | 0.0950 | 0.1074 | 0.3000 |
| 0.5 | 0.1032 | 0.1032 | 0.1032 | 0.1074 | 0.5000 |
| 0.7 | 0.1070 | 0.1070 | 0.1114 | 0.1074 | 0.7000 |

## MCT sensitivity

| MCT (min) | Connections | Miss rate | Brier pooled | Brier Mondrian | Cost calibrated (r=0.3) | Cost point (r=0.3) |
|---|---|---|---|---|---|---|
| 30 | 2,439 | 10.9% | 0.0751 | 0.0749 | 0.0905 | 0.0965 |
| 45 | 2,272 | 10.7% | 0.0743 | 0.0742 | 0.0887 | 0.0950 |
| 60 | 2,130 | 10.8% | 0.0765 | 0.0764 | 0.0955 | 0.0950 |
| 90 | 1,794 | 11.1% | 0.0741 | 0.0740 | 0.0919 | 0.0948 |
