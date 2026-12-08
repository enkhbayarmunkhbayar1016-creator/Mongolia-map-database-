"""Omnogovi suitability endpoints. Inputs are read from data/omnogovi.

Expected files and the config schema are documented in data/omnogovi/README.md.
"""

from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path
from typing import Any, Dict, List

import geopandas as gpd
import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, Query
from shapely.ops import unary_union

from app.services import omnogovi_criteria
from app.services import omnogovi_model as model

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "omnogovi"
STUDY_AREA_FILE = "study_area.geojson"
CRITERIA_FILE = "criteria.geojson"
CONFIG_FILE = "config.json"
TEMPERATURE_FILE = "temperature_daily.csv"
EXPECTED_FILES = (STUDY_AREA_FILE, CRITERIA_FILE, CONFIG_FILE, TEMPERATURE_FILE)

router = APIRouter(prefix="/api/omnogovi", tags=["omnogovi"])


def _missing_files(names) -> List[str]:
    return [name for name in names if not (DATA_DIR / name).is_file()]


def _require_files(names) -> None:
    missing = _missing_files(names)
    if missing:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Missing Omnogovi input(s) in data/omnogovi: {', '.join(missing)}. "
                "See data/omnogovi/README.md for the expected files."
            ),
        )


def _load_config() -> Dict[str, Any]:
    _require_files([CONFIG_FILE])
    try:
        return json.loads((DATA_DIR / CONFIG_FILE).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=422, detail=f"config.json is not valid JSON: {exc}")


def _json_value(value: Any) -> Any:
    if isinstance(value, (float, np.floating)) and not math.isfinite(float(value)):
        return None
    if isinstance(value, np.generic):
        return value.item()
    return value


def _reclass(values: np.ndarray, spec: Dict[str, Any]) -> np.ndarray:
    kind = spec.get("type")
    if kind == "threshold":
        return model.reclass_threshold(
            values, spec["threshold"], higher_is_better=spec.get("higher_is_better", True)
        )
    if kind == "linear":
        return model.reclass_linear(
            values, spec["low"], spec["high"], increasing=spec.get("increasing", True)
        )
    if kind == "triangle":
        return model.reclass_triangle(values, spec["a"], spec["b"], spec["c"])
    if kind == "classes":
        return model.reclass_classes(values, spec["breaks"], spec["scores"])
    raise ValueError(f"unknown reclass type {kind!r}")


def _weights(config: Dict[str, Any], names: List[str]) -> Dict[str, float]:
    mode = config.get("weighting", "expert")
    criteria = config["criteria"]
    if mode == "equal":
        return model.equal_weights(names)
    if mode == "rank":
        order = config.get("rank_order", [])
        if sorted(order) != sorted(names):
            raise ValueError("rank_order must list every criterion exactly once")
        return model.rank_order_weights(order)
    if mode == "expert":
        return model.normalize_weights({name: criteria[name]["weight"] for name in names})
    raise ValueError(f"unknown weighting {mode!r}")


def _read_layer(file_name: str, crs) -> gpd.GeoDataFrame:
    _require_files([file_name])
    layer = gpd.read_file(DATA_DIR / file_name)
    if layer.crs is None:
        raise HTTPException(status_code=422, detail=f"{file_name} has no CRS")
    return layer.to_crs(crs)


def _exclusion_geometries(config: Dict[str, Any], study_geom, crs) -> list:
    geoms = []
    for file_name in config.get("exclusions", []):
        geoms.append(unary_union(_read_layer(file_name, crs).geometry))
    for item in config.get("exclusion_buffers", []):
        layer = _read_layer(item["file"], crs)
        geoms.append(
            model.buffer_then_clip(layer.geometry, study_geom, float(item["distance_m"]))
        )
    return geoms


@router.get("/status")
def status() -> Dict[str, Any]:
    """List the expected input files and whether each is present."""
    return {
        "data_dir": "data/omnogovi",
        "files": {name: (DATA_DIR / name).is_file() for name in EXPECTED_FILES},
    }


@router.post("/run")
def run_suitability() -> Dict[str, Any]:
    """Reclass each criterion, combine them by WLC, and return per-feature results.

    Areas are in square kilometres and require a projected CRS in metres.
    """
    config = _load_config()
    _require_files([STUDY_AREA_FILE, CRITERIA_FILE])
    study = gpd.read_file(DATA_DIR / STUDY_AREA_FILE)
    if study.crs is None or not study.crs.is_projected:
        raise HTTPException(status_code=422, detail="study_area.geojson needs a projected CRS in metres")
    crs = study.crs
    study_geom = unary_union(study.geometry)

    try:
        exclusions = _exclusion_geometries(config, study_geom, crs)
        study_area = model.erase(study_geom, exclusions)
        if study_area.is_empty:
            raise ValueError("exclusions remove the whole study area")

        criteria_layer = _read_layer(CRITERIA_FILE, crs)
        criteria_layer = criteria_layer[criteria_layer.intersects(study_area)]
        specs = config["criteria"]
        names = list(specs)
        weights = _weights(config, names)

        values = {name: criteria_layer[name].astype(float).to_numpy() for name in names}
        layers = {name: _reclass(values[name], specs[name]["reclass"]) for name in names}
        wlc = model.weighted_linear_combination(layers, weights)

        threshold_names = [n for n in names if specs[n]["reclass"].get("type") == "threshold"]
        boolean_pass = (
            model.boolean_and(*(layers[n] for n in threshold_names)) if threshold_names else None
        )
    except (ValueError, KeyError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    features = []
    for pos, (index, row) in enumerate(criteria_layer.iterrows()):
        clipped_km2 = row.geometry.intersection(study_area).area / 1e6
        features.append(
            {
                "id": _json_value(index),
                "wlc_score": _json_value(wlc[pos]),
                "boolean_pass": _json_value(boolean_pass[pos]) if boolean_pass is not None else None,
                "area_km2": _json_value(clipped_km2),
            }
        )

    return {
        "units": {"area": "km2", "wlc_score": "0-1 weighted average of reclassed criteria"},
        "study_area_km2": study_area.area / 1e6,
        "weighting": config.get("weighting", "expert"),
        "weights": weights,
        "boolean_and_criteria": threshold_names,
        "features": features,
    }


@router.get("/database-suitability")
def database_suitability() -> Dict[str, Any]:
    """Desertification, fire and mining suitability per aimag, from database/ files.

    Higher suitability means lower pressure. Missing criteria drop out and the
    remaining weights are renormalized per aimag (see `criteria_used`).
    """
    try:
        table = omnogovi_criteria.build_criteria_table()
        scored = omnogovi_criteria.score_aimags(table)
    except (OSError, KeyError, ValueError) as exc:
        raise HTTPException(status_code=500, detail=f"database criteria failed: {exc}")
    ranking = scored.sort_values("suitability", ascending=False, na_position="last")
    return {
        "units": {
            "degradation_pct": "% of valid area",
            "desert_change_pct": "% change in mean monthly desert area",
            "fire_count_mean": "occurrences per year",
            "mining_ha": "hectares",
            "suitability": "0-1 WLC over available criteria; higher is more suitable",
        },
        "criteria": omnogovi_criteria.CRITERIA,
        "omnogovi": omnogovi_criteria.omnogovi_result(scored),
        "aimags": [
            {"aimag": name, **{k: _json_value(v) for k, v in row.items()}}
            for name, row in ranking.iterrows()
        ],
    }


@router.get("/gdd")
def growing_degree_days(
    last_spring_frost: date = Query(..., description="YYYY-MM-DD; excluded from the season"),
    first_fall_frost: date = Query(..., description="YYYY-MM-DD; excluded from the season"),
    base: float = Query(model.GDD_BASE_C, description="Base temperature in degrees Celsius"),
) -> Dict[str, Any]:
    """Growing degree-days (C*day) between the frost dates, plus monthly and annual totals."""
    _require_files([TEMPERATURE_FILE])
    table = pd.read_csv(DATA_DIR / TEMPERATURE_FILE)
    missing_cols = {"date", "tmax", "tmin"} - set(table.columns)
    if missing_cols:
        raise HTTPException(
            status_code=422,
            detail=f"temperature_daily.csv is missing column(s): {', '.join(sorted(missing_cols))}",
        )
    dates = list(pd.to_datetime(table["date"]).dt.date)
    tmax = table["tmax"].astype(float).to_numpy()
    tmin = table["tmin"].astype(float).to_numpy()
    try:
        season = model.growing_season_gdd(
            dates, tmax, tmin, last_spring_frost, first_fall_frost, base=base
        )
        daily = model.daily_gdd(tmax, tmin, base)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    monthly = model.aggregate_by_period(dates, daily, "month")
    annual = model.aggregate_by_period(dates, daily, "year")
    return {
        "units": {"gdd": "C*day", "base_c": base},
        "last_spring_frost": last_spring_frost.isoformat(),
        "first_fall_frost": first_fall_frost.isoformat(),
        "growing_season_gdd": _json_value(season),
        "monthly_gdd": {f"{y:04d}-{m:02d}": _json_value(v) for (y, m), v in monthly.items()},
        "annual_gdd": {str(y): _json_value(v) for (y,), v in annual.items()},
    }
