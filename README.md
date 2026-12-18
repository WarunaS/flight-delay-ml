# ✈️ flight-delay-ml

**Honest prediction intervals for flight arrival delay that know when the plane is running late.**

![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![LightGBM](https://img.shields.io/badge/model-LightGBM-brightgreen)
![Conformal](https://img.shields.io/badge/uncertainty-conformal%20prediction-purple)
![License: MIT](https://img.shields.io/badge/license-MIT-yellow)

Most delay models give you one number: *"this flight will be 12 minutes late."*
This project gives you a range you can trust instead: *"90% chance it arrives
between 5 minutes early and 60 minutes late."* The range is also adjusted for the
aircraft's **rotation**, meaning what happened on the plane's previous flight.

Everything runs on public US Bureau of Transportation Statistics (BTS) data:
**14 million flights** (2024–2025), with a replication on 2006–2008 data.

---

## 💡 The idea

An aircraft flies several legs a day. If its inbound flight lands late and the
scheduled turnaround is short, the delay carries forward. Delay models know this
on average. Their **uncertainty**, however, is usually worst exactly on those
flights: a "90% interval" might cover only 80% of them.

The project asks:

> At a fixed target coverage, does calibrating prediction intervals **separately
> for each rotation state** reduce the worst coverage error across groups of
> flights, and how much wider do the intervals get?

Each flight is put into one of four **rotation regimes**, using only information
available before departure:

| Regime | Meaning |
|---|---|
| `first_leg` | First flight of the aircraft's day (no inbound leg) |
| `inbound_on_time` | Inbound flight arrived less than 15 min late |
| `inbound_late_slack` | Inbound was late, but the turnaround has ≥ 30 min to absorb it |
| `inbound_late_tight` | Inbound was late **and** the turnaround is tight |

## 📊 Results (held-out test set, Sep–Dec 2025, 986,915 flights)

**90% target coverage:**

| Method | Overall coverage | Worst-group coverage error | Mean width |
|---|---|---|---|
| LightGBM quantiles (no calibration) | 86.0% | 4.6 pts | 69.0 min |
| Split conformal, pooled | 88.8% | 2.7 pts | 73.4 min |
| **Mondrian conformal by rotation regime** | **88.8%** | **1.8 pts** | **73.5 min** |
| Negative control (regimes shuffled) | 88.8% | 2.7 pts | 73.4 min |

- Calibrating per rotation regime **cuts the worst-group coverage error by about a
  third** (+0.9 pts, 95% CI [0.5, 1.3]) and costs only **0.1 min** of extra interval width.
- The hardest group, `inbound_late_tight`, goes from **87.3% to 89.0%** coverage.
- When the regime labels are shuffled, the gain disappears, so it comes from the rotation information.
- Adding rotation features to the model lowers median absolute error from
  **26.7 to 22.6 min** overall, and from **67.9 to 32.8 min** on tight late turnarounds.
- The same pattern holds on the independent 2006–2008 data (+0.7 pts, CI [0.2, 1.0]).

The full tables, with bootstrap confidence intervals, are in [`reports/`](reports/).

## 🚀 Quick start

```bash
git clone https://github.com/WarunaS/flight-delay-ml.git
cd flight-delay-ml

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"            # or: uv pip install -e ".[dev]"

python -m pytest                   # unit tests, a few seconds
```

> **macOS:** LightGBM needs OpenMP, so run `brew install libomp` first.

Check the whole pipeline end to end on synthetic data (about 1 minute):

```bash
scripts/run_all.sh --synthetic
```

## 📥 Getting the data

The raw data is about 1 GB and isn't stored in the repo. The scripts download it
and convert it to monthly ZIPs in `data/raw/`.

| Study | Period | Source | Command |
|---|---|---|---|
| Main | Jan 2024 – Dec 2025 | [BTS mirror on Hugging Face](https://huggingface.co/datasets/rwcitek/bts) | `python scripts/import_hf.py 2024 2025` |
| Replication | May 2006 – Apr 2008 | [ASA Data Expo 2009](https://doi.org/10.7910/DVN/HG7NV7) (CC0) | `python scripts/import_dataexpo.py 2006 2007 2008` |

After the replication download, remove the months outside the study window:
`rm data/raw/dataexpo/bts_2006_0[1-4].zip`

A small sample is included in [`data/sample/`](data/sample/): every flight of a
random 2% of aircraft, one file per month, so rotations stay intact. Use it to
explore the data format without downloading anything.

## 🔁 Reproducing the results

```bash
scripts/run_all.sh                                        # main study, validation set
DATA=dataexpo RAW=data/raw/dataexpo scripts/run_all.sh   # replication study
```

A full run takes about 30 minutes per study on a 10-core laptop with 16 GB RAM.

The test-set results above were produced **once**, with `--final`. Every
`--final` run is logged in `reports/test_openings_<data>.json`, so the test set
can be shown to have been opened only once. You don't need to run it again:
the test results are already in [`reports/`](reports/).

### Pipeline steps

| Step | Script | What it does |
|---|---|---|
| 1. Rotation reconstruction | `scripts/gate1.py YEAR MONTH` | Chains each aircraft's flights by tail number and checks the match quality |
| 2. Quantile models | `scripts/train_stage1.py` | Naive baseline, and LightGBM with and without rotation features |
| 3. Conformal calibration | `scripts/stage2_conformal.py` | Pooled vs Mondrian (per-regime) conformal, plus a negative control |
| 4. Connection risk | `scripts/stage3_risk.py` | Probability of missing a connection, reliability, and a cost-based decision simulation |
| 5. Export | `scripts/export_app.py` | Calibrated example flights as JSON |

Use `--data bts` or `--data dataexpo` (`--tag` for `train_stage1.py`) to pick the study.

## 🧠 Method in brief

1. **Rotation features.** Flights are linked by tail number to recover the inbound leg, its delay,
   the scheduled turnaround slack and the position in the day's rotation. Only
   information known before departure is used (see the [leakage audit](docs/leakage-audit.md)).
2. **Quantile regression.** LightGBM predicts the 5th–95th percentiles of arrival delay.
3. **Conformal calibration (CQR).** A separate calibration period corrects the
   intervals so they reach the target coverage:
   - *pooled*: one correction for all flights
   - *Mondrian*: one correction **per rotation regime**
4. **Honest evaluation.** The data is split by time (train → calibration → validation → test).
   Confidence intervals come from a bootstrap over days.
5. **Connection risk.** Calibrated intervals give *p(miss) = 1 − F(slack)*, which is
   scored with the Brier score and reliability curves and used in a decision simulation.

## 📁 Project layout

```
src/flightdelay/      core library
  ingest.py           BTS loading, time-zone-safe arrival dates
  rotation.py         tail-number chaining, inbound delay, turnaround slack
  features.py         pre-departure features and rotation regimes
  models.py           naive baseline + LightGBM quantile models
  conformal.py        split conformal: pooled and Mondrian
  evaluate.py         MAE, pinball loss, coverage and width per regime
  uncertainty.py      paired bootstrap CIs over days
  risk.py             connection-miss probability, Brier, reliability
  decision.py         cost-based decision simulation
scripts/              command-line entry points
tests/                unit tests on synthetic flights
data/sample/          small BTS sample (committed)
data/reference/       minimum connection times
models/               trained LightGBM models and conformal corrections
reports/              every result table (Markdown + JSON)
docs/                 leakage audit, development log
```

## 📜 Data and license

- Flight records: US Bureau of Transportation Statistics, *Reporting Carrier
  On-Time Performance* (public domain).
- Code: [MIT License](LICENSE). You're welcome to use, adapt and build on it.

Questions or ideas? Open an [issue](https://github.com/WarunaS/flight-delay-ml/issues).
