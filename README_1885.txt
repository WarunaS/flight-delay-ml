COMP1885 Individual Project - code and data guide
==================================================

Rotation-aware conformal prediction intervals for flight arrival delay.

Two studies, same code and same frozen settings:
  Main study    "bts"       Jan 2024 - Dec 2025  (BTS, via Hugging Face mirror)
  Replication   "dataexpo"  May 2006 - Apr 2008  (BTS, via ASA Data Expo 2009)

1. Requirements
   Python 3.11 or newer. On macOS, LightGBM needs:  brew install libomp
   From the project folder, create and activate a virtual environment:
     python3 -m venv .venv
     source .venv/bin/activate        (Windows: .venv\Scripts\activate)
   Activate it again in every new terminal before running anything.
   Install:  pip install -e ".[dev]"   (or: uv pip install -e ".[dev]")
   Tests:    python -m pytest          (25 tests, about 3 seconds)

2. Data sources
   Both datasets are the US Bureau of Transportation Statistics (BTS)
   "Reporting Carrier On-Time Performance" table, with tail numbers.
   The official site (transtats.bts.gov) refuses connections from outside
   the US, so the same records were obtained from two public copies.
   Raw data is not included (about 1 GB); the scripts download it.

   a) Main study: January 2024 - December 2025 (24 months)
      Hugging Face mirror of the BTS table, one Parquet file per month:
      https://huggingface.co/datasets/rwcitek/bts
      Download and convert:
        python scripts/import_hf.py 2024 2025
      Writes data/raw/bts_YYYY_MM.zip (24 files, 14.1 M flights).
      Records are BTS (US government, public domain); the mirror is MIT-licensed.

   b) Replication: May 2006 - April 2008 (24 months)
      American Statistical Association (2008) Data Expo 2009: Airline on
      time data. Harvard Dataverse. https://doi.org/10.7910/DVN/HG7NV7
      Licence: CC0 1.0.
      Download and convert:
        python scripts/import_dataexpo.py 2006 2007 2008
      Writes data/raw/dataexpo/bts_YYYY_MM.zip. The archive ends in April
      2008; delete January - April 2006, which are outside the window:
        rm data/raw/dataexpo/bts_2006_0[1-4].zip

   c) Minimum connection times: data/reference/mct.csv.
      Airports not listed use DEFAULT_MCT_MIN in src/flightdelay/config.py.
      This is a declared assumption, swept in the sensitivity analysis.

3. Representative sample (included)
   data/sample/bts_sample_YYYY_MM.zip, one per month of both studies.
   Same layout as a monthly file. Each holds every flight of a random 2% of
   aircraft (seed 1885), so rotations stay intact.

4. Reproducing the results
   Main study (2024-25):
     scripts/run_all.sh              Gate 1 per month, then Stages 1-3 on
                                     VALIDATION, then the app export
     scripts/run_all.sh --final      also evaluates the TEST partition
                                     (Gate 4). Run it once; each opening is
                                     logged in reports/test_openings_bts.json
   Replication (2006-08): same commands with two settings in front:
     DATA=dataexpo RAW=data/raw/dataexpo scripts/run_all.sh [--final]
   Smoke test:
     scripts/run_all.sh --synthetic  synthetic data, about 1 minute
   Full run: about 30 minutes per study on a 10-core laptop with 16 GB RAM.
   On macOS, prefix with "caffeinate -i" so the laptop does not sleep.

   IMPORTANT: --final has already been run, once per study (2024-25 run
   20261214T235530Z, 2006-08 run 20261215T005931Z). The report states that
   each test set was opened exactly once. Do NOT run --final again: every
   run adds an entry to reports/test_openings_<data>.json and would break
   that claim. The test results are already saved in reports/ (section 5).
   Re-running WITHOUT --final is safe: it only touches validation outputs.

   Individual steps (--data / --tag choose the study: bts or dataexpo):
     scripts/gate1.py YEAR MONTH [--zip PATH]   rotation reconstruction check
     scripts/train_stage1.py [--tag] [--zips]   baseline + LightGBM quantile models (H1)
     scripts/stage2_conformal.py [--data] [--model] [--final]
                                                pooled vs Mondrian conformal,
                                                negative control (H2, H3)
     scripts/stage3_risk.py [--data] [--final]  connection risk, reliability,
                                                decision simulation, MCT sweep (H4)
     scripts/export_app.py [--data]             example flights as JSON for the
                                                mobile demo

5. Outputs (<data> is bts or dataexpo)
   reports/gate1_YYYY_MM.md                 rotation reconstruction (match rates)
   reports/stage1_<data>.md                 models on validation, by rotation regime
   reports/stage2_<data>_valid.md           the decisive table (validation)
   reports/stage2_<data>_valid_lgbm_base.md same, for the model without rotation features
   reports/stage2_<data>_test*.md           the decisive tables (test, Gate 4)
   reports/stage3_<data>_*.md               connection risk and decisions
   reports/app_export_<data>.json           calibrated example flights for the app
   models/stage1_<data>/                    LightGBM models (one file per quantile)
   models/stage2_<data>*/                   conformal corrections (JSON)
   docs/leakage-audit.md                    feature-by-feature leakage audit
   docs/progress-log.md                     dated development log

   How to view the results: the .md files are plain-text Markdown tables;
   open them in any text editor or Markdown viewer (e.g. VS Code preview).
   Where each table in the report comes from (main study; use "dataexpo"
   in place of "bts" for the replication):
     Table 4  (Gate 1)             reports/gate1_YYYY_MM.md
     Table 5  (accuracy, H1)       reports/stage1_bts.md
     Table 6  (decisive, H2/H3)    reports/stage2_bts_test_lgbm_base.md
                                   and reports/stage2_bts_test.md
     Table 7  (decision cost, H4)  reports/stage3_bts_test.md
     Test openings log             reports/test_openings_bts.json

6. Note on synthetic data
   src/flightdelay/synthetic.py generates BTS-shaped data for the tests only.
   No result in the report comes from it.
