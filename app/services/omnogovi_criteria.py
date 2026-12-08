"""Aimag-level desertification, fire and mining criteria.

Each criterion keeps its source unit in its name. Fire uses VIIRS satellite
alert counts for Ömnögovi (data/omnogovi), which are not area burned.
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
VIIRS_ALERTS_PATH = PROJECT_ROOT / "data" / "omnogovi" / "viirs_alerts__count.csv"

OMNOGOVI = "\u00d6mn\u00f6govi"
DESERT_BASE_YEAR = 2002
DESERT_LATEST_YEAR = 2022
# 2026 is partial in the VIIRS file, so the window ends at the last complete year.
FIRE_LAST_COMPLETE_YEAR = 2025
FIRE_WINDOW_YEARS = 5
# VIIRS confidence categories: l = low, n = nominal, h = high. Low is excluded.
FIRE_CONFIDENCE_LEVELS = ("n", "h")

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
    "fire_alerts_per_1000km2_yr": {
        "unit": "VIIRS fire alerts (confidence n/h) per 1000 km2 per year, mean of 2021-2025",
        "reclass": {"type": "classes", "breaks": [0.25, 1.0], "scores": [1.0, 0.5, 0.0]},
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


def mean_annual_alerts(
    alerts: pd.DataFrame, last_year: int = FIRE_LAST_COMPLETE_YEAR, window: int = FIRE_WINDOW_YEARS
) -> float:
    """Mean yearly VIIRS alert count over `window` years ending at `last_year`.

    Only FIRE_CONFIDENCE_LEVELS are counted. Years without rows count as zero.
    Counts are alert detections, not area burned.
    """
    kept = alerts[alerts["confidence__cat"].isin(FIRE_CONFIDENCE_LEVELS)]
    yearly = kept.groupby("alert__year")["alert__count"].sum()
    years = range(last_year - window + 1, last_year + 1)
    return float(yearly.reindex(list(years), fill_value=0).mean())


def alerts_per_1000km2(mean_alerts: float, area_km2: float) -> float:
    """Alert density in alerts per 1000 km2 per year."""
    return mean_alerts / area_km2 * 1000.0


def _latest_valid_area_km2() -> Dict[str, float]:
    frame = pd.DataFrame(_load_json(TRENDS_PATH)["records"])
    frame["aimag"] = frame["aimag_name"].map(_nfc)
    latest = frame.sort_values("year").groupby("aimag").tail(1)
    return dict(zip(latest["aimag"], latest["valid_area_sqkm"].astype(float)))


def load_fire_density() -> Dict[str, float]:
    """Ömnögovi VIIRS alert density (alerts per 1000 km2 per year).

    Returns an empty dict when the VIIRS file is not in data/omnogovi.
    """
    if not VIIRS_ALERTS_PATH.is_file():
        return {}
    alerts = pd.read_csv(VIIRS_ALERTS_PATH)
    area = _latest_valid_area_km2()[OMNOGOVI]
    return {OMNOGOVI: alerts_per_1000km2(mean_annual_alerts(alerts), area)}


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
        "fire_alerts_per_1000km2_yr": load_fire_density(),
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
