# Stage 3: connection risk and decisions on the TEST partition

812,369 constructed same-carrier connections; observed timing-failure rate 13.3%. MCT: data/reference/mct.csv where listed, otherwise the declared default of 45 min.

## Reliability of p = 1 − F(T)

| Method | Brier (lower is better) | Expected calibration error |
|---|---|---|
| uncalibrated | 0.0799 | 0.0138 |
| pooled | 0.0797 | 0.0104 |
| mondrian | 0.0797 | 0.0107 |

Brier by rotation regime of the arriving flight:

| Regime | uncalibrated | pooled | mondrian |
|---|---|---|---|
| first_leg | 0.0861 | 0.0860 | 0.0860 |
| inbound_late_slack | 0.1167 | 0.1163 | 0.1162 |
| inbound_late_tight | 0.1104 | 0.1103 | 0.1104 |
| inbound_on_time | 0.0700 | 0.0697 | 0.0697 |

Reliability curve (Mondrian): predicted vs observed miss rate per bin

| Bin | n | Mean p | Observed |
|---|---|---|---|
| 0.0-0.1 | 569,051 | 0.040 | 0.044 |
| 0.1-0.2 | 97,975 | 0.150 | 0.167 |
| 0.2-0.3 | 61,176 | 0.237 | 0.264 |
| 0.3-0.4 | 26,582 | 0.347 | 0.377 |
| 0.4-0.5 | 19,404 | 0.447 | 0.488 |
| 0.5-0.6 | 8,754 | 0.547 | 0.602 |
| 0.6-0.7 | 6,009 | 0.646 | 0.704 |
| 0.7-0.8 | 4,404 | 0.750 | 0.801 |
| 0.8-0.9 | 3,703 | 0.848 | 0.887 |
| 0.9-1.0 | 15,311 | 0.964 | 0.984 |

## Decision simulation (H4): expected cost per connection, miss cost = 1

Assumed costs, swept. 'Calibrated' protects when p > cost ratio; 'point' protects when the median predicted delay exceeds the slack.

| Cost ratio | Calibrated (Mondrian) | Calibrated (pooled) | Point estimate | Never | Always |
|---|---|---|---|---|---|
| 0.05 | 0.0384 | 0.0384 | 0.0972 | 0.1335 | 0.0500 |
| 0.1 | 0.0608 | 0.0607 | 0.0996 | 0.1335 | 0.1000 |
| 0.2 | 0.0868 | 0.0868 | 0.1043 | 0.1335 | 0.2000 |
| 0.3 | 0.1020 | 0.1020 | 0.1090 | 0.1335 | 0.3000 |
| 0.5 | 0.1184 | 0.1184 | 0.1184 | 0.1335 | 0.5000 |
| 0.7 | 0.1268 | 0.1267 | 0.1278 | 0.1335 | 0.7000 |

## MCT sensitivity

| MCT (min) | Connections | Miss rate | Brier pooled | Brier Mondrian | Cost calibrated (r=0.3) | Cost point (r=0.3) |
|---|---|---|---|---|---|---|
| 30 | 830,137 | 12.3% | 0.0746 | 0.0746 | 0.0948 | 0.1008 |
| 45 | 812,369 | 13.3% | 0.0797 | 0.0797 | 0.1020 | 0.1090 |
| 60 | 780,536 | 13.2% | 0.0787 | 0.0787 | 0.1010 | 0.1079 |
| 90 | 730,771 | 11.3% | 0.0693 | 0.0694 | 0.0879 | 0.0935 |
