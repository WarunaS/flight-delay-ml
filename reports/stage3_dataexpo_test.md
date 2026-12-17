# Stage 3: connection risk and decisions on the TEST partition

752,883 constructed same-carrier connections; observed timing-failure rate 15.0%. MCT: data/reference/mct.csv where listed, otherwise the declared default of 45 min.

## Reliability of p = 1 − F(T)

| Method | Brier (lower is better) | Expected calibration error |
|---|---|---|
| uncalibrated | 0.0856 | 0.0097 |
| pooled | 0.0856 | 0.0122 |
| mondrian | 0.0855 | 0.0121 |

Brier by rotation regime of the arriving flight:

| Regime | uncalibrated | pooled | mondrian |
|---|---|---|---|
| first_leg | 0.0890 | 0.0891 | 0.0891 |
| inbound_late_slack | 0.1173 | 0.1173 | 0.1173 |
| inbound_late_tight | 0.1122 | 0.1121 | 0.1121 |
| inbound_on_time | 0.0782 | 0.0782 | 0.0782 |

Reliability curve (Mondrian): predicted vs observed miss rate per bin

| Bin | n | Mean p | Observed |
|---|---|---|---|
| 0.0-0.1 | 461,421 | 0.038 | 0.031 |
| 0.1-0.2 | 82,091 | 0.152 | 0.138 |
| 0.2-0.3 | 69,658 | 0.241 | 0.234 |
| 0.3-0.4 | 43,366 | 0.350 | 0.318 |
| 0.4-0.5 | 37,047 | 0.448 | 0.418 |
| 0.5-0.6 | 18,999 | 0.547 | 0.511 |
| 0.6-0.7 | 12,434 | 0.645 | 0.607 |
| 0.7-0.8 | 7,859 | 0.747 | 0.725 |
| 0.8-0.9 | 4,830 | 0.846 | 0.843 |
| 0.9-1.0 | 15,178 | 0.963 | 0.976 |

## Decision simulation (H4): expected cost per connection, miss cost = 1

Assumed costs, swept. 'Calibrated' protects when p > cost ratio; 'point' protects when the median predicted delay exceeds the slack.

| Cost ratio | Calibrated (Mondrian) | Calibrated (pooled) | Point estimate | Never | Always |
|---|---|---|---|---|---|
| 0.05 | 0.0351 | 0.0350 | 0.0985 | 0.1501 | 0.0500 |
| 0.1 | 0.0576 | 0.0576 | 0.1024 | 0.1501 | 0.1000 |
| 0.2 | 0.0896 | 0.0896 | 0.1103 | 0.1501 | 0.2000 |
| 0.3 | 0.1113 | 0.1113 | 0.1181 | 0.1501 | 0.3000 |
| 0.5 | 0.1339 | 0.1339 | 0.1339 | 0.1501 | 0.5000 |
| 0.7 | 0.1433 | 0.1433 | 0.1497 | 0.1501 | 0.7000 |

## MCT sensitivity

| MCT (min) | Connections | Miss rate | Brier pooled | Brier Mondrian | Cost calibrated (r=0.3) | Cost point (r=0.3) |
|---|---|---|---|---|---|---|
| 30 | 799,794 | 15.0% | 0.0870 | 0.0870 | 0.1131 | 0.1193 |
| 45 | 752,883 | 15.0% | 0.0856 | 0.0855 | 0.1113 | 0.1181 |
| 60 | 718,775 | 13.5% | 0.0777 | 0.0777 | 0.1007 | 0.1063 |
| 90 | 685,205 | 11.9% | 0.0710 | 0.0710 | 0.0909 | 0.0955 |
