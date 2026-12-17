# Stage 3: connection risk and decisions on the VALID partition

513,508 constructed same-carrier connections; observed timing-failure rate 15.8%. MCT: data/reference/mct.csv where listed, otherwise the declared default of 45 min.

## Reliability of p = 1 − F(T)

| Method | Brier (lower is better) | Expected calibration error |
|---|---|---|
| uncalibrated | 0.0869 | 0.0064 |
| pooled | 0.0869 | 0.0070 |
| mondrian | 0.0869 | 0.0072 |

Brier by rotation regime of the arriving flight:

| Regime | uncalibrated | pooled | mondrian |
|---|---|---|---|
| first_leg | 0.0912 | 0.0911 | 0.0911 |
| inbound_late_slack | 0.1189 | 0.1188 | 0.1188 |
| inbound_late_tight | 0.1091 | 0.1091 | 0.1092 |
| inbound_on_time | 0.0793 | 0.0793 | 0.0793 |

Reliability curve (Mondrian): predicted vs observed miss rate per bin

| Bin | n | Mean p | Observed |
|---|---|---|---|
| 0.0-0.1 | 314,523 | 0.039 | 0.032 |
| 0.1-0.2 | 56,150 | 0.152 | 0.148 |
| 0.2-0.3 | 46,977 | 0.240 | 0.244 |
| 0.3-0.4 | 29,095 | 0.350 | 0.342 |
| 0.4-0.5 | 25,204 | 0.448 | 0.436 |
| 0.5-0.6 | 12,981 | 0.547 | 0.537 |
| 0.6-0.7 | 8,791 | 0.646 | 0.644 |
| 0.7-0.8 | 5,364 | 0.747 | 0.760 |
| 0.8-0.9 | 3,400 | 0.847 | 0.876 |
| 0.9-1.0 | 11,023 | 0.963 | 0.979 |

## Decision simulation (H4): expected cost per connection, miss cost = 1

Assumed costs, swept. 'Calibrated' protects when p > cost ratio; 'point' protects when the median predicted delay exceeds the slack.

| Cost ratio | Calibrated (Mondrian) | Calibrated (pooled) | Point estimate | Never | Always |
|---|---|---|---|---|---|
| 0.05 | 0.0351 | 0.0351 | 0.1027 | 0.1580 | 0.0500 |
| 0.1 | 0.0582 | 0.0582 | 0.1068 | 0.1580 | 0.1000 |
| 0.2 | 0.0912 | 0.0913 | 0.1149 | 0.1580 | 0.2000 |
| 0.3 | 0.1139 | 0.1139 | 0.1230 | 0.1580 | 0.3000 |
| 0.5 | 0.1392 | 0.1392 | 0.1392 | 0.1580 | 0.5000 |
| 0.7 | 0.1503 | 0.1502 | 0.1553 | 0.1580 | 0.7000 |

## MCT sensitivity

| MCT (min) | Connections | Miss rate | Brier pooled | Brier Mondrian | Cost calibrated (r=0.3) | Cost point (r=0.3) |
|---|---|---|---|---|---|---|
| 30 | 546,509 | 15.6% | 0.0874 | 0.0874 | 0.1142 | 0.1220 |
| 45 | 513,508 | 15.8% | 0.0869 | 0.0869 | 0.1139 | 0.1230 |
| 60 | 488,676 | 14.1% | 0.0782 | 0.0782 | 0.1020 | 0.1094 |
| 90 | 469,143 | 12.5% | 0.0721 | 0.0721 | 0.0930 | 0.0990 |
