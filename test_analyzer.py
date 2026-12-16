"""Модульные тесты версии 2 (верификация исправленных дефектов)."""
import pandas as pd
import pytest

import analyzer_v2 as a


@pytest.fixture
def frame():
    return pd.DataFrame({
        "housing_median_age": [5, 20, 30, 52],
        "total_rooms": [100, 200, 300, 4000],
        "total_bedrooms": [10, None, 30, 400],
        "population": [50, 60, 70, 80],
        "median_income": [1.0, 2.0, 3.0, 4.0],
        "median_house_value": [50_000, 120_000, 500001, 500001],
        "ocean_proximity": ["A", "A", "B", "B"],
    })


def test_fill_missing_uses_non_null_mean(frame):
    assert a.fill_missing(frame, "total_bedrooms") == 1
    assert frame["total_bedrooms"][1] == pytest.approx(440 / 3)


def test_describe_median_even_count():
    assert a.describe_column(pd.Series([4, 1, 3, 2]))["median"] == 2.5


def test_iqr_bounds():
    low, high = a.iqr_bounds(pd.Series([1, 2, 3, 4, 5]))
    assert (low, high) == (-1.0, 7.0)


def test_find_outliers_detects_extreme(frame):
    assert list(a.find_outliers(frame, "total_rooms")["total_rooms"]) == [4000]


def test_aggregate_min_is_real_minimum(frame):
    assert a.aggregate_by(frame, "ocean_proximity")["B"]["min_value"] == 500001


def test_anomalies_cover_cap_values(frame):
    res = a.count_anomalies(frame)
    assert res["age_capped"] == 1 and res["value_capped"] == 2


def test_age_group_boundaries(frame):
    assert list(a.age_group(frame)) == ["new", "middle", "old", "very_old"]


def test_shares_not_truncated():
    assert a.shares({"x": 1}, 3) == {"x": 33.33}


def test_summary_tiers(frame):
    s = a.build_summary(frame)
    assert (s["low"], s["mid"], s["top"]) == (1, 1, 2)


def test_load_data_empty(tmp_path):
    p = tmp_path / "e.csv"
    p.write_text("a,b\n")
    with pytest.raises(ValueError):
        a.load_data(str(p))


def test_run_on_real_dataset():
    res = a.run("data/housing.csv")
    assert res["rows"] == 20640 and res["filled"] == 207
    assert res["anomalies"]["age_capped"] == 1273
    assert res["anomalies"]["value_capped"] == 965
