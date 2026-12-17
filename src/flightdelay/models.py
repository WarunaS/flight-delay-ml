"""Quantile models for arrival delay: the naive floor and gradient boosting.

Every model returns an (n_rows, n_quantiles) array of predicted delay minutes,
one column per level in `quantiles`, sorted so the columns never cross.
"""

import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from .config import QUANTILES
from .features import CATEGORICAL, TARGET


def _booster_file(alpha: float) -> str:
    return f"q{alpha * 1000:04.0f}.txt"  # 0.025 -> q0025.txt


def _non_crossing(pred: np.ndarray) -> np.ndarray:
    return np.sort(pred, axis=1)


class NaiveQuantileBaseline:
    """Historical delay quantiles per route and 3-hour departure block.

    Falls back to the origin airport, then to all flights, when a cell has too
    few training flights. This is the floor every other result is measured against.
    """

    name = "naive_route_time"

    def __init__(self, quantiles=QUANTILES, min_count: int = 30):
        self.quantiles = tuple(quantiles)
        self.min_count = min_count

    def _table(self, df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
        grouped = df.groupby(keys, observed=True)[TARGET]
        table = grouped.quantile(list(self.quantiles)).unstack()
        counts = grouped.size()
        return table[counts >= self.min_count]

    def fit(self, train: pd.DataFrame) -> "NaiveQuantileBaseline":
        train = train.assign(dep_block=train["dep_hour"] // 3)
        self.by_route = self._table(train, ["route", "dep_block"])
        self.by_origin = self._table(train, ["origin"])
        self.overall = train[TARGET].quantile(list(self.quantiles)).to_numpy()
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        df = df.assign(dep_block=df["dep_hour"] // 3)
        pred = np.tile(self.overall, (len(df), 1)).astype(float)

        origin = self.by_origin.reindex(df["origin"]).to_numpy()
        has_origin = ~np.isnan(origin).any(axis=1)
        pred[has_origin] = origin[has_origin]

        index = pd.MultiIndex.from_arrays([df["route"], df["dep_block"]])
        route = self.by_route.reindex(index).to_numpy()
        has_route = ~np.isnan(route).any(axis=1)
        pred[has_route] = route[has_route]
        return _non_crossing(pred)


DEFAULT_LGB_PARAMS = {
    "learning_rate": 0.05,
    "num_leaves": 63,
    "min_data_in_leaf": 100,
    "feature_fraction": 0.9,
    "bagging_fraction": 0.8,
    "bagging_freq": 1,
    "lambda_l2": 1.0,
    "verbose": -1,
    "seed": 1885,
}


class LGBMQuantileModel:
    """One LightGBM model per quantile (objective='quantile').

    Early stopping uses the validation partition. The calibration partition is
    never touched here: it is reserved for conformal calibration (Stage 2).
    """

    def __init__(
        self,
        name: str,
        features: list[str],
        quantiles=QUANTILES,
        params: dict | None = None,
        num_boost_round: int = 2000,
        early_stopping_rounds: int = 100,
    ):
        self.name = name
        self.features = list(features)
        self.quantiles = tuple(quantiles)
        self.params = {**DEFAULT_LGB_PARAMS, **(params or {})}
        self.num_boost_round = num_boost_round
        self.early_stopping_rounds = early_stopping_rounds
        self.boosters: dict[float, lgb.Booster] = {}
        self.categories: dict[str, list[str]] = {}

    def _matrix(self, df: pd.DataFrame) -> pd.DataFrame:
        X = df[self.features].copy()
        for col in CATEGORICAL:
            if col in X:
                X[col] = pd.Categorical(X[col].astype("string"), categories=self.categories[col])
        return X

    def fit(self, train: pd.DataFrame, valid: pd.DataFrame) -> "LGBMQuantileModel":
        self.categories = {
            c: sorted(train[c].astype("string").dropna().unique().tolist())
            for c in CATEGORICAL
            if c in self.features
        }
        X_train, X_valid = self._matrix(train), self._matrix(valid)
        for alpha in self.quantiles:
            params = {**self.params, "objective": "quantile", "alpha": alpha}
            dtrain = lgb.Dataset(X_train, label=train[TARGET])
            dvalid = lgb.Dataset(X_valid, label=valid[TARGET], reference=dtrain)
            self.boosters[alpha] = lgb.train(
                params,
                dtrain,
                num_boost_round=self.num_boost_round,
                valid_sets=[dvalid],
                callbacks=[lgb.early_stopping(self.early_stopping_rounds, verbose=False)],
            )
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        X = self._matrix(df)
        pred = np.column_stack(
            [self.boosters[a].predict(X) for a in self.quantiles]
        )
        return _non_crossing(pred)

    def save(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        for alpha, booster in self.boosters.items():
            booster.save_model(str(directory / _booster_file(alpha)))
        meta = {
            "name": self.name,
            "features": self.features,
            "quantiles": self.quantiles,
            "categories": self.categories,
            "params": self.params,
            "best_iterations": {str(a): b.best_iteration for a, b in self.boosters.items()},
        }
        (directory / "meta.json").write_text(json.dumps(meta, indent=2))

    @classmethod
    def load(cls, directory: Path) -> "LGBMQuantileModel":
        meta = json.loads((directory / "meta.json").read_text())
        model = cls(meta["name"], meta["features"], tuple(meta["quantiles"]), meta["params"])
        model.categories = meta["categories"]
        model.boosters = {
            a: lgb.Booster(model_file=str(directory / _booster_file(a))) for a in model.quantiles
        }
        return model
