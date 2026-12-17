# Progress log

A dated record of work, decisions and problems. It supports the
incremental-development evidence, the Self-reflection chapter and Appendix A.
Add an entry every working session.

## 2026-12-14: project set up, Gate 1 code

**Done**
- Created the project, separate from the Maestro mobile app.
- Wrote the BTS download, ingest and rotation-chaining code, and the Gate 1 report script.
- Added 8 unit tests on synthetic flights:
  - time-zone arrival dates
  - leg linking
  - continuity breaks
  - overnight stops
  - cancelled and diverted legs
  - Gate 1 statistics

**Decisions**
- **Arrival date:** recovered from the scheduled elapsed time, because BTS times are local and can cross midnight.
- **Turnaround:** compared in local time at the shared airport, so no time-zone table is needed.
- **Maximum turnaround: 6 h.** A test run with 12 h linked overnight stops into one rotation, which removes the "first flight of the day" regime. Needs a sensitivity check later.
- **Cancelled legs:** left out of the chain, but kept as rows (separate regime).
- **Gate 1 thresholds**, set before seeing real data:
  - tail coverage ≥ 95%
  - continuity ≥ 90%
  - To confirm with the supervisor.

**Problems**
- The BTS server reset scripted download requests from this machine. Workaround: download in a browser and pass `--zip`.

**AI use** (for the Declaration of AI use)
- Claude (Anthropic) helped scaffold this code. I need to review and understand every module before relying on it.

**Next**
- Run Gate 1 on a real BTS month and record the numbers here.
- Start the claim-to-paper matrix (Gate 2).

## 2026-12-14 (later): Stage 1 modelling code

**Done**
- Installed LightGBM 4.7 (needed `brew install libomp` on macOS).
- Wrote `features.py`, `dataset.py`, `split.py`, `models.py`, `evaluate.py` and `scripts/train_stage1.py`.
- Models: naive route × time quantiles, LightGBM quantile without rotation, and LightGBM quantile with rotation (7 quantiles each).
- 15 tests pass, including leakage tests: no post-prediction column is a feature, and a "not departed yet" inbound gives only a lower bound.
- End-to-end run on SYNTHETIC data works (about 14 s). The numbers are meaningless and are only a smoke test.

**Decisions**
- **Prediction time:** 60 min before scheduled departure.
- **Inbound information at prediction time:** first try used only the inbound's arrival delay. With 30–60 min turnarounds the inbound has usually not landed by then, so the model saw almost nothing and the "inbound late, tight" regime vanished. Changed to step through the inbound leg:
  - actual arrival delay if it has landed;
  - otherwise its departure delay if it has departed;
  - otherwise a lower bound.
  - This is what a live system can know.
- **Draft regime thresholds** (to freeze in week 5):
  - "late" = at least 15 min
  - "tight" = remaining slack under 30 min
- **Split:** chronological by whole days, 60/15/10/15. Results are on validation only; the test set is untouched.
- **Scope:** cancelled and diverted flights are excluded from the regression set, and their counts are reported separately.

**Blocked**
- BTS download still refused from this machine. The real data must be downloaded in a browser.

**AI use**
- Claude (Anthropic) wrote this code with me. Review every module before the supervisor meeting.

## 2026-12-14 (later): Stages 2 and 3, Gate 4 guard, leakage audit

**Done**
- **Stage 2 (H2, H3):** `conformal.py` (CQR, pooled and Mondrian), `uncertainty.py` (day-level bootstrap, paired across methods) and `scripts/stage2_conformal.py` (the decisive table plus the permuted-label negative control).
- **Stage 3 (H4):** `risk.py` (`p = 1 − F(T)`, Brier, reliability), `connections.py` (same-carrier connections built from BTS), `decision.py` (cost-ratio sweep) and `scripts/stage3_risk.py` (with an MCT sensitivity sweep).
- **Gate 4 guard:** the test partition opens only with `--final`, and every opening is logged.
- **App export:** `scripts/export_app.py` writes calibrated example flights in the app's JSON shape.
- **Leakage audit:** `docs/leakage-audit.md` drafted (Gate 3 deliverable). Needs my review and sign-off.
- **Run everything:** `scripts/run_all.sh`.
- **Tests:** 24 pass. One shows on a controlled example that pooled calibration meets 90% overall but under-covers a noisy group, and Mondrian restores 90% in each group.

**Decisions**
- **Quantiles:** added 2.5% and 97.5% so the report can show 80/90/95% coverage, as the proposal states.
- **Minimum stratum size:** 200 calibration flights per regime, pre-registered. Smaller regimes fall back to pooled, and this is reported.
- **Connections:** built same-carrier at the same airport, with slack T in [0, 120] min. Outcome = arrival delay > T (the timing-failure label BTS supports).
- **MCT:** a default of 45 min as a declared assumption, swept over 30/45/60/90. `data/reference/mct.csv` holds cited values only.

**Still needed**
- Real BTS months in `data/raw/`. Every number so far comes from synthetic data and must not be reported.

## 2026-12-14 (evening): first real results (VALIDATION only, test set untouched)

**Data change (to discuss with the supervisor)**
- TranStats (transtats.bts.gov) refuses connections from Canada, from both my browser and scripts.
- Switched to the same BTS on-time records republished by the American Statistical Association: *Data Expo 2009: Airline on time data*, Harvard Dataverse, https://doi.org/10.7910/DVN/HG7NV7, licence CC0 1.0.
- Added `scripts/import_dataexpo.py`.
- Consequence: the window is **May 2006 – April 2008 (24 months)**, not a "recent" window as the proposal said. The research question (calibration method) does not depend on the year, but this must be stated as a deviation and a limitation.

**Gate 1:** PASS for all 24 months. Tail coverage is about 100%, and continuity is 99.5–99.8% each month.

**Dataset:** 6,729,046 completed flights between the top 40 airports, split chronologically by day. Validation = 73 days and 659,494 flights. Calibration = 1,026,737 flights.

**H1: rotation features (Stage 1, validation)**

| Model | MAE all | MAE inbound late and tight | 90% width |
|---|---|---|---|
| Naive route × time | 21.6 | 51.2 | 90.8 |
| LightGBM without rotation | 21.3 | 51.1 | 87.7 |
| LightGBM with rotation | **17.8** | **24.7** | **70.8** |

- Strong support: the error on late, tight flights is roughly halved and intervals are narrower.

**H2/H3: conformal calibration, 90% target (Stage 2, validation, 95% CIs over 73 days)**

| Base model | Method | Coverage | Worst-group error | Mean width | Reduction vs pooled |
|---|---|---|---|---|---|
| without rotation | pooled | 89.3% | **11.0 pts** (late and tight: 79.0%) | 90.0 | — |
| without rotation | Mondrian | 89.6% | **1.0 pts** | 95.4 | **+10.0 pts [7.9, 11.1]** |
| without rotation | permuted control | 89.3% | 11.0 pts | 90.0 | 0.0 |
| with rotation | pooled | 89.5% | 1.1 pts | 74.0 | — |
| with rotation | Mondrian | 89.5% | 0.5 pts | 74.2 | +0.6 pts [−0.3, 1.1] (n.s.) |
| with rotation | permuted control | 89.5% | 1.1 pts | 74.0 | 0.0 |

**Interpretation (draft)**
- **H2 is supported.** With a model that does not know the rotation state, pooled conformal reaches 89.3% overall but only 79.0% on late-inbound, tight-turnaround flights. "True on average, wrong where it matters."
- **H3 is supported for that model.** Mondrian lifts the group to 89.5% (worst-group error 11.0 → 1.0 pts, CI excludes 0), at a width cost of +5.4 min. The negative control shows no gain, so the grouping drives the result.
- **When rotation features are already in the model, most of the problem disappears.** Pooled is then only 1.1 pts off, and Mondrian adds a small, non-significant gain.
- **Story for the report:** rotation information must enter somewhere, either as features or as calibration strata. Either route closes the subgroup gap, and the features route also gives narrower intervals.

**H4: connections (Stage 3, validation)**
- 513,508 same-carrier connections built; 15.8% timing-failure rate.
- Reliability of p is excellent (ECE about 0.007).
- Calibrated policy vs point-estimate rule, expected cost per connection:
  - 0.035 vs 0.103 at r = 0.05
  - 0.114 vs 0.123 at r = 0.3
  - equal at r = 0.5, as theory predicts
- The conclusion holds across MCT 30/45/60/90.

**Change:** `stage2_conformal.py` now adds a model suffix to its outputs (e.g. `stage2_bts_valid_lgbm_base.md`), so comparing models no longer overwrites the main report.

**Next**
- Freeze the regime thresholds (15 / 30 min).
- Sign off the leakage audit.
- Agree the deviation with the supervisor.
- Then run `scripts/run_all.sh --final` and `scripts/stage2_conformal.py --final --model lgbm_base`, once.

## 2026-12-14: regime thresholds frozen

- **Frozen before the test set is opened:** late inbound ≥ 15 min, tight slack < 30 min. These are the values used in all validation runs; nothing was tuned.
- **Why 15 min:** the standard BTS on-time cut-off (a flight is "late" at 15 min or more).
- **Why 30 min:** the 25th percentile of scheduled turnaround on linked legs in the first 16 months (May 2006 – Aug 2007, 7.47 M legs, all before the test period: p10 25, p25 30, p50 41, p75 57). The Gate 1 reports show the same figure month by month. Test data was not used.
- `config.py` now marks the thresholds as FROZEN.

## 2026-12-14: main study moved to recent data (Jan 2024 – Dec 2025)

**Why:** the 2006–08 Data Expo window misses today's airline network (mergers, regional carriers, post-COVID schedules), and the proposal planned recent data.

**Source:** BTS Reporting Carrier On-Time Performance, accessed via the public Hugging Face mirror `rwcitek/bts` (TranStats still blocks Canada). New importer: `scripts/import_hf.py`. 24 of 24 months downloaded, 14.1 M flights, tail numbers 99.0–100% filled. The 2024 total (7.08 M) matches the BTS yearly figure.

**Study design now**
- **Main study, `bts`:** Jan 2024 – Dec 2025, raw files in `data/raw/`.
- **Replication, `dataexpo`:** May 2006 – Apr 2008, raw files moved to `data/raw/dataexpo/`, and all its models and reports renamed from `bts` to `dataexpo`. Its numbers are unchanged.
- `run_all.sh` now takes `DATA` and `RAW`; `train_stage1.py` takes `--tag`. Same code, same settings, same thresholds for both.

**Results (2024–25, VALIDATION only; test still closed)**
- Gate 1 PASS for all 24 months.
- 6,672,186 completed flights at the top 40 airports. Validation: 73 days (3 Jul – 13 Sep 2025), 664,018 flights. Test: 14 Sep – 31 Dec 2025.
- Stage 1, MAE (min): naive 27.5, lgbm_base 26.7, **lgbm_rotation 22.6**. On late inbound + tight turnaround: 73.5 / 67.9 / **32.8**.
- Stage 2, model without rotation features: pooled conformal 90.5% overall but **81.8% on late/tight**. Mondrian lifts it to 91.8%: worst-group error 8.2 → 1.8 pts, **reduction +6.4 pts [4.2, 8.8]**, width +7.3 min.
- Stage 2, model with rotation features: pooled 1.1 pts, Mondrian 0.8 pts, reduction +0.3 [−0.3, 0.8] (n.s.).
- Negative control passes for both models.
- Stage 3: 549,703 connections, 15.3% failures, ECE about 0.011. Expected cost, calibrated vs point rule: 0.039 vs 0.100 at r = 0.05; 0.112 vs 0.118 at r = 0.3; equal at 0.5. Holds across MCT 30/45/60/90.

**Same pattern as 2006–08:** rotation information closes the subgroup coverage gap either as features or as Mondrian strata. The conclusion replicates across two eras 17 years apart.

**Open point:** scheduled turnarounds are longer now (p25 = 43 min in 2024–25, against 30 min in 2006–08). Decide whether "tight < 30 min" stays, before the test set is opened.

## 2026-12-14: "tight" cut-off kept at 30 min for both studies

- **Decision:** late inbound ≥ 15 min and tight slack < 30 min stay frozen for both studies. Decided before either test set was opened.
- **Reason, restated:** "tight" means that less than 30 min of scheduled ground time **remains** after the inbound delay (`turnaround_slack_obs`). That is a physical rule: under about 30 min an aircraft cannot be unloaded, serviced and boarded, so the delay carries forward. It is not tied to a percentile.
- **Correction to the earlier entry:** 30 min also happened to be the 25th percentile of scheduled turnaround in 2006–08. In 2024–25 that percentile is 43 min, because turnarounds are longer. The cut-off does not follow it.
- **Why not change it:** re-choosing a cut-off after the validation results would be tuning on results. The 2024–25 tight group is large enough to analyse: 84,510 calibration and 57,352 validation flights.
- **Consequence:** no retraining; the 2024–25 run above stands.

## 2026-12-15: FINAL TEST RESULTS (Gate 4), both studies, opened once each

Test sets opened exactly once per study: `reports/test_openings_bts.json` (run 20261214T235530Z) and `reports/test_openings_dataexpo.json` (run 20261215T005931Z), three logged reads each (stage 2 twice, stage 3 once). No settings were changed after the openings.

**Decisive table, 90% target, TEST partition**

| Study | Model | Pooled: worst-group error | Mondrian: worst-group error | Reduction [95% CI] | Late/tight coverage, pooled → Mondrian |
|---|---|---|---|---|---|
| 2024–25 | without rotation | 22.4 pts | 4.4 pts | **+18.0 [17.0, 19.0]** | 67.6% → 85.6% |
| 2024–25 | with rotation | 2.7 pts | 1.8 pts | +0.9 [0.5, 1.3] | 87.3% → 89.0% |
| 2006–08 | without rotation | 11.1 pts | 1.3 pts | **+9.9 [8.3, 10.6]** | 78.9% → 88.8% |
| 2006–08 | with rotation | 1.7 pts | 1.0 pts | +0.7 [0.2, 1.0] | 88.3% → 89.2% |

- **H2, H3 confirmed on test in both eras.** Without rotation information, pooled conformal badly under-covers late-inbound, tight-turnaround flights. Mondrian by rotation regime fixes most of the gap. With rotation features in the model, the remaining gain is small but now significant in both studies.
- **Overall coverage is 88.5–89.2%, slightly below 90%,** in every method and both studies (validation was 89.5–90.5%). Cause: the test months (Sep–Dec 2025; Jan–Apr 2008) come after the calibration months (Mar–Jul), so exchangeability holds only approximately. This is a known limit of split conformal under time shift; report it, do not correct it.
- **Negative control:** passes in three of four runs. In 2006–08 without rotation, the automatic check printed "significantly positive". The permuted-label reduction there is **+0.006 pts** (CI [0.001, 0.012] pts), against +9.9 pts for the real grouping: statistically detectable, practically zero (about 1/1,600 of the real effect). The pre-registered rule had no practical margin; this is disclosed, and the conclusion stands because the real effect is three orders of magnitude larger.

**H4, connections (test)**
- 2024–25: 812,369 connections, 13.3% failures, ECE about 0.011. Cost calibrated vs point: 0.038 vs 0.097 at r = 0.05; 0.102 vs 0.109 at r = 0.3; equal at 0.5.
- 2006–08: 752,883 connections, 15.0% failures. 0.035 vs 0.099 at r = 0.05; 0.111 vs 0.118 at r = 0.3; equal at 0.5.
- Supported in both eras.

**Status:** experiments complete. No further `--final` runs.
