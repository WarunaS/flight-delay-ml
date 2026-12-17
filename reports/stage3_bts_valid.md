# Stage 3: connection risk and decisions on the VALID partition

549,703 constructed same-carrier connections; observed timing-failure rate 15.3%. MCT: data/reference/mct.csv where listed, otherwise the declared default of 45 min.

## Reliability of p = 1 − F(T)

| Method | Brier (lower is better) | Expected calibration error |
|---|---|---|
| uncalibrated | 0.0860 | 0.0074 |
| pooled | 0.0861 | 0.0111 |
| mondrian | 0.0861 | 0.0113 |

Brier by rotation regime of the arriving flight:

| Regime | uncalibrated | pooled | mondrian |
|---|---|---|---|
| first_leg | 0.0894 | 0.0896 | 0.0895 |
| inbound_late_slack | 0.1177 | 0.1178 | 0.1178 |
| inbound_late_tight | 0.1099 | 0.1099 | 0.1100 |
| inbound_on_time | 0.0783 | 0.0783 | 0.0783 |

Reliability curve (Mondrian): predicted vs observed miss rate per bin

| Bin | n | Mean p | Observed |
|---|---|---|---|
| 0.0-0.1 | 327,029 | 0.044 | 0.037 |
| 0.1-0.2 | 77,768 | 0.152 | 0.131 |
| 0.2-0.3 | 55,902 | 0.238 | 0.221 |
| 0.3-0.4 | 26,045 | 0.349 | 0.325 |
| 0.4-0.5 | 21,732 | 0.448 | 0.433 |
| 0.5-0.6 | 11,154 | 0.549 | 0.546 |
| 0.6-0.7 | 8,273 | 0.647 | 0.647 |
| 0.7-0.8 | 5,528 | 0.746 | 0.759 |
| 0.8-0.9 | 3,671 | 0.847 | 0.876 |
| 0.9-1.0 | 12,601 | 0.963 | 0.981 |

## Decision simulation (H4): expected cost per connection, miss cost = 1

Assumed costs, swept. 'Calibrated' protects when p > cost ratio; 'point' protects when the median predicted delay exceeds the slack.

| Cost ratio | Calibrated (Mondrian) | Calibrated (pooled) | Point estimate | Never | Always |
|---|---|---|---|---|---|
| 0.05 | 0.0386 | 0.0386 | 0.0995 | 0.1525 | 0.0500 |
| 0.1 | 0.0627 | 0.0627 | 0.1032 | 0.1525 | 0.1000 |
| 0.2 | 0.0934 | 0.0934 | 0.1107 | 0.1525 | 0.2000 |
| 0.3 | 0.1118 | 0.1118 | 0.1182 | 0.1525 | 0.3000 |
| 0.5 | 0.1332 | 0.1332 | 0.1332 | 0.1525 | 0.5000 |
| 0.7 | 0.1443 | 0.1443 | 0.1482 | 0.1525 | 0.7000 |

## MCT sensitivity

| MCT (min) | Connections | Miss rate | Brier pooled | Brier Mondrian | Cost calibrated (r=0.3) | Cost point (r=0.3) |
|---|---|---|---|---|---|---|
| 30 | 560,921 | 13.8% | 0.0806 | 0.0806 | 0.1037 | 0.1091 |
| 45 | 549,703 | 15.3% | 0.0861 | 0.0861 | 0.1118 | 0.1182 |
| 60 | 527,308 | 14.9% | 0.0841 | 0.0841 | 0.1094 | 0.1158 |
| 90 | 494,467 | 12.6% | 0.0738 | 0.0738 | 0.0944 | 0.0997 |
