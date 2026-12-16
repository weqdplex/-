"""Тесты, выявляющие скрытые дефекты версии 1 (ожидаемо падают)."""
import analyzer_v1 as a


def rows():
    keys = ["housing_median_age", "total_rooms", "total_bedrooms", "population",
            "median_income", "median_house_value", "ocean_proximity"]
    data = [(5, 100, 10, 50, 1.0, 50000, "A"), (20, 200, None, 60, 2.0, 120000, "A"),
            (30, 300, 30, 70, 3.0, 500001, "B"), (52, 4000, 400, 80, 4.0, 500001, "B")]
    return [dict(zip(keys, d)) for d in data]


def test_fill_missing_mean():
    r = rows()
    a.fill_missing_bedrooms(r)
    assert abs(r[1]["total_bedrooms"] - 440 / 3) < 1e-9


def test_median_unsorted_odd():
    assert a.compute_median([3, 1, 2]) == 2


def test_median_even():
    assert a.compute_median([1, 2, 3, 4]) == 2.5


def test_min_value_per_group():
    assert a.aggregate_by_proximity(rows())["B"]["min_value"] == 500001


def test_population_outliers_use_population():
    r = rows()
    r[3]["population"] = 100000
    assert len(a.find_outliers_population(r)) == 1


def test_anomalies_cap():
    r = rows()
    a.fill_missing_bedrooms(r)
    assert a.count_anomalies(r)["age_capped"] == 1


def test_share_precision():
    assert a.shares({"x": 1}, 3)["x"] == 33.33
