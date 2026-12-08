from datetime import date

import numpy as np
import pandas as pd
import pytest
from shapely.geometry import Point, box

from app.services import omnogovi_model as m


def test_normalize_weights_scales_to_one():
    weights = m.normalize_weights({"slope": 2, "water": 6})
    assert weights == pytest.approx({"slope": 0.25, "water": 0.75})
    assert sum(weights.values()) == pytest.approx(1.0)


def test_normalize_weights_rejects_negative_or_zero_total():
    with pytest.raises(ValueError):
        m.normalize_weights({"a": -1, "b": 2})
    with pytest.raises(ValueError):
        m.normalize_weights({"a": 0, "b": 0})


def test_rank_order_weights_sum_to_one_and_decrease():
    weights = m.rank_order_weights(["first", "second", "third"])
    assert sum(weights.values()) == pytest.approx(1.0)
    assert weights["first"] > weights["second"] > weights["third"]
    assert weights["first"] == pytest.approx((1 + 1 / 2 + 1 / 3) / 3)


def test_wlc_requires_weights_summing_to_one():
    layers = {"a": np.array([1.0]), "b": np.array([0.0])}
    with pytest.raises(ValueError, match="sum to 1"):
        m.weighted_linear_combination(layers, {"a": 0.5, "b": 0.6})


def test_wlc_scores_weighted_sum():
    layers = {"a": np.array([1.0, 0.5]), "b": np.array([0.0, 1.0])}
    score = m.weighted_linear_combination(layers, m.equal_weights(["a", "b"]))
    assert score == pytest.approx([0.5, 0.75])


def test_threshold_boundary_value_passes():
    result = m.reclass_threshold([0.29, 0.3, 0.31, np.nan], 0.3)
    assert result[0] == 0.0
    assert result[1] == 1.0
    assert result[2] == 1.0
    assert np.isnan(result[3])


def test_class_breaks_are_lower_inclusive():
    result = m.reclass_classes([0, 4.99, 5, 10, 11], breaks=[5, 10], scores=[0, 0.5, 1])
    assert list(result) == [0, 0, 0.5, 1, 1]


def test_linear_reclass_clips_outside_range():
    result = m.reclass_linear([-5, 0, 7.5, 15, 30], 0, 15, increasing=False)
    assert result == pytest.approx([1.0, 1.0, 0.5, 0.0, 0.0])


def test_boolean_and_or_on_binary_layers():
    a = np.array([1.0, 1.0, 0.0, np.nan])
    b = np.array([1.0, 0.0, 0.0, 1.0])
    assert list(m.boolean_and(a, b)[:3]) == [1.0, 0.0, 0.0]
    assert list(m.boolean_or(a, b)[:3]) == [1.0, 1.0, 0.0]
    assert np.isnan(m.boolean_and(a, b)[3])


def test_boolean_overlay_rejects_non_binary_values():
    with pytest.raises(ValueError):
        m.boolean_and(np.array([0.5]))


def test_buffer_then_clip_keeps_interior_from_outside_feature():
    study_area = box(0, 0, 10, 10)
    outside_point = Point(-1, 5)
    result = m.buffer_then_clip([outside_point], study_area, distance=2)
    expected = Point(-1, 5).buffer(2).intersection(study_area)
    assert result.area == pytest.approx(expected.area)
    assert result.area > 0


def test_clip_then_buffer_loses_exterior_buffer_extent():
    study_area = box(0, 0, 10, 10)
    outside_point = Point(-1, 5)
    buffer_first = m.buffer_then_clip([outside_point], study_area, distance=2)
    clip_first = m.clip_then_buffer([outside_point], study_area, distance=2)
    assert buffer_first.area > 0
    assert clip_first.is_empty


def test_erase_removes_exclusion_and_keeps_rest():
    study_area = box(0, 0, 10, 10)
    result = m.erase(study_area, [box(0, 0, 5, 10)])
    assert result.area == pytest.approx(50.0)


def test_daily_gdd_zero_when_mean_below_base():
    assert m.daily_gdd(8.0, 2.0, base=10.0) == pytest.approx(0.0)


def test_daily_gdd_mean_above_base():
    assert m.daily_gdd(20.0, 10.0, base=10.0) == pytest.approx(5.0)


def test_daily_gdd_rejects_tmax_below_tmin():
    with pytest.raises(ValueError):
        m.daily_gdd(5.0, 9.0)


def test_growing_season_excludes_frost_days():
    dates = [date(2024, 4, 30), date(2024, 5, 1), date(2024, 5, 2), date(2024, 5, 3)]
    tmax = [30.0, 30.0, 30.0, 30.0]
    tmin = [20.0, 20.0, 20.0, 20.0]
    total = m.growing_season_gdd(
        dates, tmax, tmin, last_spring_frost=date(2024, 5, 1), first_fall_frost=date(2024, 5, 3)
    )
    assert total == pytest.approx(15.0)


def test_growing_season_returns_zero_without_days_in_window():
    dates = [date(2024, 1, 1)]
    total = m.growing_season_gdd(
        dates, [30.0], [20.0], date(2024, 5, 1), date(2024, 9, 1)
    )
    assert total == 0.0


def test_growing_season_rejects_inverted_frost_dates():
    with pytest.raises(ValueError):
        m.growing_season_gdd([], [], [], date(2024, 9, 1), date(2024, 5, 1))


def test_aggregate_by_month_and_year():
    dates = [date(2024, 1, 5), date(2024, 1, 20), date(2025, 2, 1)]
    values = [1.0, 2.0, 4.0]
    assert m.aggregate_by_period(dates, values, "month") == {(2024, 1): 3.0, (2025, 2): 4.0}
    assert m.aggregate_by_period(dates, values, "year") == {(2024,): 3.0, (2025,): 4.0}


def test_unit_conversions_are_explicit():
    assert m.hectares_to_km2(100) == pytest.approx(1.0)
    assert m.per_sq_mile_to_per_km2(2.589988110336) == pytest.approx(1.0)


def test_wlc_available_renormalizes_over_present_criteria():
    layers = {"a": np.array([1.0, np.nan, np.nan]), "b": np.array([0.0, 0.5, np.nan])}
    weights = {"a": 0.6, "b": 0.4}
    score = m.weighted_linear_combination_available(layers, weights)
    assert score[0] == pytest.approx(0.6)
    assert score[1] == pytest.approx(0.5)
    assert np.isnan(score[2])


def test_criteria_thresholds_and_weights():
    from app.services import omnogovi_criteria as c

    degradation = c.CRITERIA["degradation_pct"]["reclass"]
    assert c._reclass(np.array([0.0, 10.0, 20.0]), degradation) == pytest.approx([1.0, 0.5, 0.0])
    mining = c.CRITERIA["mining_ha"]["reclass"]
    assert c._reclass(np.array([99.9, 100.0, 500.0]), mining) == pytest.approx([1.0, 0.5, 0.0])
    assert sum(spec["weight"] for spec in c.CRITERIA.values()) == pytest.approx(1.0)


def test_fire_alerts_use_only_nominal_and_high_confidence():
    from app.services import omnogovi_criteria as c

    alerts = pd.DataFrame(
        {
            "alert__year": [2024, 2024, 2024],
            "alert__count": [10, 5, 100],
            "confidence__cat": ["n", "h", "l"],
        }
    )
    assert c.mean_annual_alerts(alerts, last_year=2024, window=1) == pytest.approx(15.0)


def test_fire_missing_years_count_as_zero():
    from app.services import omnogovi_criteria as c

    alerts = pd.DataFrame(
        {"alert__year": [2025], "alert__count": [20], "confidence__cat": ["n"]}
    )
    assert c.mean_annual_alerts(alerts, last_year=2025, window=5) == pytest.approx(4.0)
    assert c.alerts_per_1000km2(20.0, 164132.34) == pytest.approx(20.0 / 164.13234)


def test_omnogovi_suitability_uses_fire_criterion():
    from app.services import omnogovi_criteria as c

    scored = c.score_aimags(c.build_criteria_table())
    result = c.omnogovi_result(scored)
    assert result["fire_alerts_per_1000km2_yr"] is not None
    assert result["fire_alerts_per_1000km2_yr"] > 0
    assert result["criteria_used"] == 4
    assert result["mining_ha"] == pytest.approx(1725.5)
    assert 0.0 <= result["suitability"] <= 1.0
