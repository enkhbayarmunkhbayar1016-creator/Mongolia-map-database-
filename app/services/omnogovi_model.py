"""Omnogovi suitability model: reclass, weighted overlay, buffer/clip ordering, GDD.

Units are explicit in names and docstrings. Areas are square kilometres (km2)
unless a name says otherwise; hectares convert with HECTARE_TO_KM2. Temperatures
are degrees Celsius and degree-days are in C*day.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Dict, Iterable, Mapping, Sequence, Tuple

import numpy as np
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

GDD_BASE_C = 10.0
HECTARE_TO_KM2 = 0.01
SQ_MILE_TO_KM2 = 2.589988110336
WEIGHT_TOLERANCE = 1e-9


def hectares_to_km2(values):
    """Convert an area in hectares to square kilometres."""
    return np.asarray(values, dtype=float) * HECTARE_TO_KM2


def per_sq_mile_to_per_km2(values):
    """Convert a density in persons per square mile to persons per km2."""
    return np.asarray(values, dtype=float) / SQ_MILE_TO_KM2


def reclass_threshold(values, threshold, *, higher_is_better=True):
    """Binary step reclass: 1 where the criterion passes the threshold, else 0.

    The threshold itself passes. NaN stays NaN (no-data is not unsuitable).
    """
    arr = np.asarray(values, dtype=float)
    passed = arr >= threshold if higher_is_better else arr <= threshold
    return np.where(np.isnan(arr), np.nan, passed.astype(float))


def reclass_classes(values, breaks: Sequence[float], scores: Sequence[float]):
    """Step reclass into classes. Lower bounds are inclusive.

    With breaks [b1, b2] and scores [s0, s1, s2], values below b1 get s0,
    values in [b1, b2) get s1, and values >= b2 get s2.
    """
    breaks_arr = np.asarray(breaks, dtype=float)
    if np.any(np.diff(breaks_arr) <= 0):
        raise ValueError("breaks must be strictly increasing")
    if len(scores) != len(breaks_arr) + 1:
        raise ValueError("scores must have one more entry than breaks")
    arr = np.asarray(values, dtype=float)
    idx = np.searchsorted(breaks_arr, arr, side="right")
    score_arr = np.asarray(scores, dtype=float)
    result = score_arr[np.clip(idx, 0, len(score_arr) - 1)]
    return np.where(np.isnan(arr), np.nan, result)


def reclass_linear(values, low: float, high: float, *, increasing=True):
    """Fuzzy linear reclass. Membership is 0 at `low` and 1 at `high` (or reversed).

    Values outside [low, high] are clipped to 0 or 1.
    """
    if not low < high:
        raise ValueError("low must be less than high")
    arr = np.asarray(values, dtype=float)
    membership = np.clip((arr - low) / (high - low), 0.0, 1.0)
    if not increasing:
        membership = 1.0 - membership
    return np.where(np.isnan(arr), np.nan, membership)


def reclass_triangle(values, a: float, b: float, c: float):
    """Fuzzy triangle reclass: 0 at `a`, 1 at peak `b`, 0 at `c`."""
    if not a < b < c:
        raise ValueError("require a < b < c")
    arr = np.asarray(values, dtype=float)
    rising = (arr - a) / (b - a)
    falling = (c - arr) / (c - b)
    membership = np.clip(np.minimum(rising, falling), 0.0, 1.0)
    return np.where(np.isnan(arr), np.nan, membership)


def normalize_weights(weights: Mapping[str, float]) -> Dict[str, float]:
    """Scale non-negative expert weights so they sum to 1."""
    if not weights:
        raise ValueError("at least one weight is required")
    values = np.asarray(list(weights.values()), dtype=float)
    if not np.all(np.isfinite(values)) or np.any(values < 0):
        raise ValueError("weights must be finite and non-negative")
    total = values.sum()
    if total <= 0:
        raise ValueError("weights must sum to a positive value")
    return {name: float(w) / total for name, w in weights.items()}


def equal_weights(names: Sequence[str]) -> Dict[str, float]:
    """Equal weights: 1/n for each criterion."""
    if not names:
        raise ValueError("at least one criterion name is required")
    share = 1.0 / len(names)
    return {name: share for name in names}


def rank_order_weights(names_in_rank_order: Sequence[str]) -> Dict[str, float]:
    """Rank-order (ROC) weights. The first name is the most important.

    For rank i of n: w_i = (1/n) * sum_{k=i}^{n} (1/k). The weights sum to 1.
    """
    n = len(names_in_rank_order)
    if n == 0:
        raise ValueError("at least one criterion name is required")
    return {
        name: sum(1.0 / k for k in range(i, n + 1)) / n
        for i, name in enumerate(names_in_rank_order, start=1)
    }


def weighted_linear_combination(
    layers: Mapping[str, np.ndarray], weights: Mapping[str, float]
) -> np.ndarray:
    """WLC: score = sum(w_i * x_i). Weights must already sum to 1."""
    if set(layers) != set(weights):
        raise ValueError("layers and weights must have the same criteria")
    total = sum(weights.values())
    if abs(total - 1.0) > WEIGHT_TOLERANCE:
        raise ValueError(f"weights must sum to 1, got {total:.6f}; use normalize_weights")
    arrays = {name: np.asarray(layers[name], dtype=float) for name in weights}
    shapes = {arr.shape for arr in arrays.values()}
    if len(shapes) != 1:
        raise ValueError("all layers must have the same shape")
    score = np.zeros(shapes.pop(), dtype=float)
    for name, arr in arrays.items():
        score = score + weights[name] * arr
    return score


def weighted_linear_combination_available(
    layers: Mapping[str, np.ndarray], weights: Mapping[str, float]
) -> np.ndarray:
    """WLC over the criteria that are available in each cell.

    Missing values (NaN) drop out and the remaining weights are renormalized to
    sum to 1 per cell. Cells with no available criterion are NaN.
    """
    if set(layers) != set(weights):
        raise ValueError("layers and weights must have the same criteria")
    arrays = {name: np.asarray(layers[name], dtype=float) for name in weights}
    if len({arr.shape for arr in arrays.values()}) != 1:
        raise ValueError("all layers must have the same shape")
    shape = next(iter(arrays.values())).shape
    numerator = np.zeros(shape, dtype=float)
    denominator = np.zeros(shape, dtype=float)
    for name, arr in arrays.items():
        available = ~np.isnan(arr)
        numerator = numerator + np.where(available, weights[name] * arr, 0.0)
        denominator = denominator + np.where(available, weights[name], 0.0)
    with np.errstate(divide="ignore", invalid="ignore"):
        score = numerator / denominator
    return np.where(denominator > 0, score, np.nan)


def _as_binary(layer) -> np.ndarray:
    arr = np.asarray(layer, dtype=float)
    if not np.all(np.isnan(arr) | (arr == 0.0) | (arr == 1.0)):
        raise ValueError("boolean overlay requires layers with values 0, 1 or NaN")
    return arr


def boolean_and(*layers) -> np.ndarray:
    """Boolean AND of binary layers (minimum, equal to the product for 0/1)."""
    if not layers:
        raise ValueError("at least one layer is required")
    return np.minimum.reduce([_as_binary(layer) for layer in layers])


def boolean_or(*layers) -> np.ndarray:
    """Boolean OR of binary layers (maximum, the union of 1 cells)."""
    if not layers:
        raise ValueError("at least one layer is required")
    return np.maximum.reduce([_as_binary(layer) for layer in layers])


def _union(geometries: Iterable[BaseGeometry]) -> BaseGeometry:
    return unary_union(list(geometries))


def buffer_then_clip(
    features: Iterable[BaseGeometry], study_area: BaseGeometry, distance: float
) -> BaseGeometry:
    """Buffer every feature first, then clip to the study area.

    Features outside the study area still contribute their buffer inside it.
    Distance and geometries must use a projected CRS in metres.
    """
    _check_distance(distance)
    return _union(f.buffer(distance) for f in features).intersection(study_area)


def clip_then_buffer(
    features: Iterable[BaseGeometry], study_area: BaseGeometry, distance: float
) -> BaseGeometry:
    """Clip features to the study area first, then buffer.

    This loses buffer extent for features just outside the study area, which is
    why buffer_then_clip is the correct order. Kept to show the difference.
    """
    _check_distance(distance)
    buffered = [
        clipped.buffer(distance)
        for clipped in (f.intersection(study_area) for f in features)
        if not clipped.is_empty
    ]
    if not buffered:
        return study_area.difference(study_area)
    return _union(buffered).intersection(study_area)


def erase(study_area: BaseGeometry, exclusions: Iterable[BaseGeometry]) -> BaseGeometry:
    """Remove exclusion areas from the study area, keeping the rest of its geometry."""
    exclusion = _union(exclusions)
    if exclusion.is_empty:
        return study_area
    return study_area.difference(exclusion)


def _check_distance(distance: float) -> None:
    if distance < 0:
        raise ValueError("buffer distance must be non-negative")


def daily_gdd(tmax, tmin, base: float = GDD_BASE_C):
    """Daily growing degree-days (C*day): max(0, (Tmax + Tmin) / 2 - base).

    NaN temperatures propagate as NaN. Tmax below Tmin is rejected.
    """
    tmax_arr = np.asarray(tmax, dtype=float)
    tmin_arr = np.asarray(tmin, dtype=float)
    if np.any(tmax_arr < tmin_arr):
        raise ValueError("tmax must not be below tmin")
    mean = (tmax_arr + tmin_arr) / 2.0
    return np.maximum(0.0, mean - base)


def growing_season_gdd(
    dates: Sequence[date],
    tmax,
    tmin,
    last_spring_frost: date,
    first_fall_frost: date,
    base: float = GDD_BASE_C,
) -> float:
    """Sum GDD over days strictly between the last spring and first fall frost.

    The frost days themselves are excluded. Returns 0.0 when no days fall in the
    window. Any NaN temperature inside the window makes the result NaN.
    """
    if last_spring_frost >= first_fall_frost:
        raise ValueError("last_spring_frost must be before first_fall_frost")
    gdd = daily_gdd(tmax, tmin, base)
    if gdd.shape != (len(dates),):
        raise ValueError("dates, tmax and tmin must have the same length")
    in_window = np.array(
        [last_spring_frost < d < first_fall_frost for d in dates], dtype=bool
    )
    if not in_window.any():
        return 0.0
    return float(np.sum(gdd[in_window]))


def aggregate_by_period(
    dates: Sequence[date], values, period: str = "month"
) -> Dict[Tuple[int, ...], float]:
    """Sum daily values into monthly keys (year, month) or annual keys (year,)."""
    if period not in ("month", "year"):
        raise ValueError("period must be 'month' or 'year'")
    arr = np.asarray(values, dtype=float)
    if arr.shape != (len(dates),):
        raise ValueError("dates and values must have the same length")
    totals: Dict[Tuple[int, ...], float] = defaultdict(float)
    for d, value in zip(dates, arr):
        key: Tuple[int, ...] = (d.year, d.month) if period == "month" else (d.year,)
        totals[key] += float(value)
    return dict(sorted(totals.items()))
