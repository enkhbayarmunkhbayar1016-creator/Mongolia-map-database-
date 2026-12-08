"""Aimag-level desertification, fire and mining criteria built from database/ files.

Each criterion keeps its source unit in its name. Ömnögovi has no fire record in
nso_forest_fires.json, so its fire criterion is None and drops out of the WLC.
"""

from __future__ import annotations

import json
import unicodedata
from pathlib import Path
from typing import Dict, Optional

import numpy as np
import pandas as pd

from app.services import omnogovi_model as model

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_DIR = PROJECT_ROOT / "database"
TRENDS_PATH = DATABASE_DIR / "trends_earth_land_degradation.json"
MONTHLY_DESERT_PATH = DATABASE_DIR / "mongolia_desert_monthly_aimags.csv"
FIRE_PATH = DATABASE_DIR / "nso_forest_fires.json"
MINING_PATH = DATABASE_DIR / "mrpam_mining_work_area.json"

OMNOGOVI = "\u00d6mn\u00f6govi"
DESERT_BASE_YEAR = 2002
DESERT_LATEST_YEAR = 2022
FIRE_WINDOW_YEARS = 5
FIRE_AGGREGATE_LABELS = frozenset(
    {"Total", "Western region", "Khangai region", "Central region", "Eastern region"}
)

# Reclass rules and expert weights. Thresholds are documented assumptions for
# review, not values taken from the source files.
CRITERIA = {
    "degradation_pct": {
        "unit": "% of valid area degraded (Trends.Earth, latest period)",
        "reclass": {"type": "linear", "low": 0.0, "high": 20.0, "increasing": False},
        "weight": 0.30,
    },
    "desert_change_pct": {
        "unit": "% change in mean monthly desert area, 2002 to 2022",
        "reclass": {"type": "linear", "low": 0.0, "high": 50.0, "increasing": False},
        "weight": 0.25,
    },
    "fire_count_mean": {
        "unit": "forest/wildland fire occurrences per year, mean of last 5 years",
        "reclass": {"type": "classes", "breaks": [10.0, 50.0], "scores": [1.0, 0.5, 0.0]},
        "weight": 0.25,
    },
    "mining_ha": {
        "unit": "hectares of mining work area, latest year (MRPAM)",
        "reclass": {"type": "classes", "breaks": [100.0, 500.0], "scores": [1.0, 0.5, 0.0]},
        "weight": 0.20,
    },
}


def _nfc(name: str) -> str:
    return unicodedata.normalize("NFC", name)


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_degradation() -> Dict[str, float]:
    """Latest Trends.Earth degraded_percent per aimag."""
    frame = pd.DataFrame(_load_json(TRENDS_PATH)["records"])
    frame["aimag"] = frame["aimag_name"].map(_nfc)
    latest = frame.sort_values("year").groupby("aimag").tail(1)
    return dict(zip(latest["aimag"], latest["degraded_percent"].astype(float)))


def load_desert_change() -> Dict[str, float]:
    """Percent change in mean monthly desert area between 2002 and 2022."""
    frame = pd.read_csv(MONTHLY_DESERT_PATH)
    frame["aimag"] = frame["aimag_name"].map(_nfc)
    yearly = frame.groupby(["aimag", "year"])["desert_area_sqkm"].mean().reset_index()
    base = yearly[yearly.year == DESERT_BASE_YEAR].set_index("aimag")["desert_area_sqkm"]
    latest = yearly[yearly.year == DESERT_LATEST_YEAR].set_index("aimag")["desert_area_sqkm"]
    change = (latest - base) / base * 100.0
    return {name: float(value) for name, value in change.dropna().items()}


def load_fire_counts() -> Dict[str, float]:
    """Mean fire occurrences over the last FIRE_WINDOW_YEARS with data, per region label."""
    raw = _load_json(FIRE_PATH)
    dims = raw["dimension"]
    region_dim, year_dim = raw["id"]
    regions = sorted(dims[region_dim]["category"]["index"].items(), key=lambda kv: kv[1])
    years = sorted(dims[year_dim]["category"]["index"].items(), key=lambda kv: kv[1])
    labels = dims[region_dim]["category"]["label"]
    year_labels = dims[year_dim]["category"]["label"]
    n_years = len(years)
    values = raw["value"]
    out: Dict[str, float] = {}
    for code, r_idx in regions:
        label = _nfc(labels[code].strip())
        if label in FIRE_AGGREGATE_LABELS:
            continue
        recent = []
        for code_y, y_idx in years:
            year = int(year_labels[code_y])
            value = values[r_idx * n_years + y_idx]
            if value is not None:
                recent.append((year, float(value)))
        recent = sorted(recent, reverse=True)[:FIRE_WINDOW_YEARS]
        if recent:
            out[label] = float(np.mean([v for _, v in recent]))
    return out


def load_mining_ha() -> Dict[str, float]:
    """Latest MRPAM mining work area per aimag, in hectares."""
    records = _load_json(MINING_PATH)["records"]
    out: Dict[str, float] = {}
    for name, by_year in records.items():
        if not by_year:
            continue
        latest_year = max(by_year)
        out[_nfc(name)] = float(by_year[latest_year])
    return out


def build_criteria_table() -> pd.DataFrame:
    """One row per aimag with each criterion value (NaN where unavailable)."""
    sources = {
        "degradation_pct": load_degradation(),
        "desert_change_pct": load_desert_change(),
        "fire_count_mean": load_fire_counts(),
        "mining_ha": load_mining_ha(),
    }
    names = sorted(set().union(*(set(s) for s in sources.values())))
    table = pd.DataFrame(index=pd.Index(names, name="aimag"))
    for column, values in sources.items():
        table[column] = pd.Series(values, dtype=float).reindex(table.index)
    return table


def score_aimags(table: pd.DataFrame) -> pd.DataFrame:
    """Reclass each criterion and combine with WLC over the available criteria."""
    layers = {}
    for name, spec in CRITERIA.items():
        values = table[name].to_numpy(dtype=float)
        layers[name] = _reclass(values, spec["reclass"])
    weights = model.normalize_weights({name: spec["weight"] for name, spec in CRITERIA.items()})
    scored = table.copy()
    scored["suitability"] = model.weighted_linear_combination_available(layers, weights)
    scored["criteria_used"] = np.sum(
        [~np.isnan(layers[name]) for name in CRITERIA], axis=0
    )
    return scored


def _reclass(values: np.ndarray, spec: Dict) -> np.ndarray:
    if spec["type"] == "linear":
        return model.reclass_linear(
            values, spec["low"], spec["high"], increasing=spec["increasing"]
        )
    if spec["type"] == "classes":
        return model.reclass_classes(values, spec["breaks"], spec["scores"])
    raise ValueError(f"unsupported reclass type {spec['type']!r}")


def omnogovi_result(scored: pd.DataFrame) -> Optional[dict]:
    if OMNOGOVI not in scored.index:
        return None
    row = scored.loc[OMNOGOVI]
    return {
        name: (None if pd.isna(row[name]) else float(row[name]))
        for name in list(CRITERIA) + ["suitability", "criteria_used"]
    }
