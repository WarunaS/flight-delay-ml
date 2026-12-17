"""Shared loading for Stages 2-3: the modelling table, the saved model, calibrated
predictions per partition, and the guard that keeps the test set closed.
"""

import json
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from .config import INTERIM_DIR, MODELS_DIR, REPORTS_DIR, SEED
from .conformal import ConformalCalibrator
from .features import TARGET
from .models import LGBMQuantileModel

METHODS = ("uncalibrated", "pooled", "mondrian", "mondrian_permuted")


class TestSetClosed(RuntimeError):
    pass


def load_table(tag: str) -> pd.DataFrame:
    path = INTERIM_DIR / f"model_table_{tag}.parquet"
    if not path.exists():
        raise FileNotFoundError(f"{path} not found: run scripts/train_stage1.py first")
    return pd.read_parquet(path)


def load_model(tag: str, name: str = "lgbm_rotation") -> LGBMQuantileModel:
    return LGBMQuantileModel.load(MODELS_DIR / f"stage1_{tag}" / name)


def open_partition(table: pd.DataFrame, partition: str, tag: str, final: bool) -> pd.DataFrame:
    """Return one partition. The test partition needs `final=True`, and every
    opening is appended to reports/test_openings_<tag>.json so it is on record.

    Scripts started by one `run_all.sh --final` share a RUN_ID, so they count as
    one opening; a script run on its own counts as its own opening."""
    if partition == "test":
        if not final:
            raise TestSetClosed("The test partition is opened only with --final (Gate 4).")
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        log = REPORTS_DIR / f"test_openings_{tag}.json"
        openings = json.loads(log.read_text()) if log.exists() else []
        openings.append({"run_id": os.environ.get("RUN_ID", now), "at": now, "script": sys.argv[0]})
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        log.write_text(json.dumps(openings, indent=2))
        runs = {o["run_id"] for o in openings}
        if len(runs) > 1:
            print(f"WARNING: test set opened in {len(runs)} separate runs. Disclose this in the report.")
    return table[table["partition"] == partition].reset_index(drop=True)


def calibrated_predictions(
    table: pd.DataFrame, model: LGBMQuantileModel, target: pd.DataFrame
) -> tuple[dict[str, np.ndarray], dict]:
    """Fit calibrators on the calibration partition; return predictions for `target`
    under each method, plus the fitted calibrators (for the report)."""
    calib = table[table["partition"] == "calib"].reset_index(drop=True)
    pred_calib, pred_target = model.predict(calib), model.predict(target)
    y_calib = calib[TARGET].to_numpy()

    pooled = ConformalCalibrator("pooled", model.quantiles).fit(pred_calib, y_calib)
    mondrian = ConformalCalibrator("mondrian", model.quantiles).fit(pred_calib, y_calib, calib["regime"])

    # Negative control: the same Mondrian procedure on randomly permuted regime
    # labels (same group sizes). If this also "helps", the grouping is not what
    # drives the result.
    rng = np.random.default_rng(SEED)
    perm_calib = pd.Series(rng.permutation(calib["regime"].to_numpy()))
    perm_target = pd.Series(rng.permutation(target["regime"].to_numpy()))
    permuted = ConformalCalibrator("mondrian", model.quantiles).fit(pred_calib, y_calib, perm_calib)

    predictions = {
        "uncalibrated": pred_target,
        "pooled": pooled.transform(pred_target),
        "mondrian": mondrian.transform(pred_target, target["regime"]),
        "mondrian_permuted": permuted.transform(pred_target, perm_target),
    }
    calibrators = {"pooled": pooled, "mondrian": mondrian, "mondrian_permuted": permuted}
    return predictions, calibrators
