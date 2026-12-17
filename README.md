# flight-delay-ml

Rotation-aware conformal prediction intervals for flight arrival delay.
MSc Data Science, COMP1885 individual project.

**Question:** at a fixed target coverage, does calibrating conformal intervals by
aircraft-rotation state reduce worst-subgroup coverage error for arrival delay,
and what does it cost in interval width?

Everything runs on public US BTS data. This project does not depend on the
Maestro app. Any app integration is a later demo that reads this project's
outputs.

## Setup

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv -e ".[dev]"
.venv/bin/python -m pytest
```

## Gate 1: rotation reconstruction (week 1)

```bash
.venv/bin/python scripts/gate1.py 2025 1
```

The script downloads one BTS month, chains each aircraft's flights by tail
number, and writes the results to `reports/gate1_2025_01.md`. If the BTS server
refuses the download, get the ZIP in a browser (see `README_1885.txt`) and pass
it with `--zip path/to/file.zip`.

## Stage 1: quantile models (baseline, LightGBM with and without rotation)

```bash
.venv/bin/python scripts/train_stage1.py              # every BTS ZIP in data/raw/
.venv/bin/python scripts/train_stage1.py --synthetic  # pipeline smoke test only
```

Builds the modelling table, splits it by time (train → calib → valid → test),
trains the three models and writes `reports/stage1_<data>.md`. Results are on
the validation partition only. The test partition stays closed until Gate 4.

LightGBM on macOS needs `brew install libomp`.

## Everything at once

```bash
scripts/run_all.sh              # Gate 1 + Stages 1-3 on validation + app export
scripts/run_all.sh --final      # also the test partition, once (Gate 4)
scripts/run_all.sh --synthetic  # pipeline check on synthetic data
```

## Layout

| Path | What |
|---|---|
| `src/flightdelay/config.py` | Paths, BTS URL, chaining rules, Gate 1 thresholds |
| `src/flightdelay/download.py` | Fetches a BTS month into `data/raw/` |
| `src/flightdelay/ingest.py` | Normalises BTS rows and recovers arrival dates across time zones |
| `src/flightdelay/rotation.py` | Chains legs by tail number: inbound delay, turnaround slack, rotation depth |
| `src/flightdelay/gate1.py` | Gate 1 statistics and report |
| `src/flightdelay/features.py` | Pre-departure features as of prediction time (leakage rules), rotation regimes |
| `src/flightdelay/dataset.py` | Raw months → modelling table (top-N airports, completed flights) |
| `src/flightdelay/split.py` | Chronological split by whole days |
| `src/flightdelay/models.py` | Naive quantile baseline, LightGBM quantile models |
| `src/flightdelay/evaluate.py` | MAE, pinball loss, interval coverage and width, per regime |
| `src/flightdelay/synthetic.py` | Synthetic BTS-shaped data for tests only |
| `src/flightdelay/conformal.py` | Split conformal (CQR): pooled and Mondrian by rotation regime |
| `src/flightdelay/uncertainty.py` | Bootstrap CIs over days, paired across methods |
| `src/flightdelay/pipeline.py` | Shared loading, calibrated predictions, test-set guard |
| `src/flightdelay/risk.py` | `p = 1 − F(T)`, Brier score, reliability curve |
| `src/flightdelay/connections.py` | Same-carrier connections built from BTS, with outcomes |
| `src/flightdelay/decision.py` | Decision simulation over assumed cost ratios (H4) |
| `scripts/stage2_conformal.py`, `scripts/stage3_risk.py`, `scripts/export_app.py` | Stages 2–3 and the app export |
| `data/reference/mct.csv` | Minimum connection times (cited rows only, default otherwise) |
| `docs/leakage-audit.md` | Gate 3 deliverable |
| `models/` | Saved LightGBM models (one file per quantile + `meta.json`), conformal corrections |
| `scripts/` | Command-line entry points |
| `tests/` | Unit tests on synthetic flights |
| `data/sample/` | Small BTS sample of whole aircraft (committed) |
| `data/raw/`, `data/interim/` | Full downloads and derived files (not committed) |
| `docs/progress-log.md` | Dated log of work and decisions (evidence of incremental development) |

## Roadmap (from the 12-week plan)

| Weeks | Step | Status |
|---|---|---|
| 1 | Gate 1: rotation reconstruction on one month | Code ready, needs a real BTS month |
| 2 | Claim-to-paper matrix (Gate 2) | Not started |
| 3–4 | Full pipeline, baselines, leakage audit (Gate 3) | Code done and tested. Audit drafted in `docs/leakage-audit.md` (needs your sign-off) |
| 5–6 | Rotation regimes frozen, rotation ablation (H1) | Code done (`train_stage1.py`). Regime thresholds are DRAFT until frozen |
| 7–8 | Split and Mondrian conformal, negative control (H2, H3) | Code done (`stage2_conformal.py`) |
| 9 | Connection risk `p = 1 − F(T)`, decision simulation (H4) | Code done (`stage3_risk.py`) |
| 10 | Final test opened once, demo (Gate 4) | Code done (`--final`, logged). App export: `export_app.py` |
| — | **Real results** | **Waiting for BTS data in `data/raw/`** |
