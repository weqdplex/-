"""Версия 2: рефакторинг модуля анализа набора данных California Housing."""
from __future__ import annotations

import sys

import pandas as pd

AGE_CAP = 52
VALUE_CAP = 500001
OUTLIER_COLUMNS = ("median_income", "total_rooms", "population")
AGE_BINS = (0, 10, 25, 40, float("inf"))
AGE_LABELS = ("new", "middle", "old", "very_old")
VALUE_BINS = (0, 100_000, 250_000, 400_000, float("inf"))
VALUE_LABELS = ("low", "mid", "high", "top")


def load_data(path: str) -> pd.DataFrame:
    """Загружает CSV-файл и проверяет, что он не пуст."""
    frame = pd.read_csv(path)
    if frame.empty:
        raise ValueError("Файл данных не содержит строк")
    return frame


def fill_missing(frame: pd.DataFrame, column: str) -> int:
    """Заполняет пропуски средним по непустым, возвращает их число."""
    missing = int(frame[column].isna().sum())
    frame[column] = frame[column].fillna(frame[column].mean())
    return missing


def describe_column(series: pd.Series) -> dict:
    """Возвращает среднее, медиану, минимум и максимум столбца."""
    return {
        "mean": float(series.mean()),
        "median": float(series.median()),
        "min": float(series.min()),
        "max": float(series.max()),
    }


def iqr_bounds(series: pd.Series, k: float = 1.5) -> tuple[float, float]:
    """Границы выбросов по правилу межквартильного размаха."""
    q1, q3 = series.quantile([0.25, 0.75])
    spread = k * (q3 - q1)
    return q1 - spread, q3 + spread


def find_outliers(frame: pd.DataFrame, column: str,
                  k: float = 1.5) -> pd.DataFrame:
    """Возвращает строки со значениями за границами IQR."""
    low, high = iqr_bounds(frame[column], k)
    return frame[(frame[column] < low) | (frame[column] > high)]


def aggregate_by(frame: pd.DataFrame, key: pd.Series | str) -> dict:
    """Агрегирует стоимость и доход по ключу группировки."""
    grouped = frame.groupby(key, observed=True)
    result = grouped.agg(
        count=("median_house_value", "size"),
        min_value=("median_house_value", "min"),
        max_value=("median_house_value", "max"),
        avg_value=("median_house_value", "mean"),
        avg_income=("median_income", "mean"),
    )
    return result.to_dict(orient="index")


def age_group(frame: pd.DataFrame) -> pd.Series:
    """Возрастная группа жилья."""
    return pd.cut(frame["housing_median_age"], AGE_BINS,
                  labels=AGE_LABELS, right=False)


def count_anomalies(frame: pd.DataFrame) -> dict:
    """Подсчитывает записи, упёршиеся в «потолок», и нелогичные записи."""
    return {
        "age_capped": int((frame["housing_median_age"] >= AGE_CAP).sum()),
        "value_capped": int((frame["median_house_value"] >= VALUE_CAP).sum()),
        "bedrooms_gt_rooms": int(
            (frame["total_bedrooms"] > frame["total_rooms"]).sum()),
    }


def segment_masks(frame: pd.DataFrame) -> dict[str, pd.Series]:
    """Булевы маски сегментов «доход/стоимость/возраст»."""
    value, income, age = (frame["median_house_value"],
                          frame["median_income"], frame["housing_median_age"])
    old, cheap = age >= 30, value < 150_000
    return {
        "old_low": old & cheap,
        "old_high": old & ~cheap,
        "new_low": ~old & cheap,
        "new_high": ~old & ~cheap,
        "rich_expensive": (income >= 6) & (value >= 300_000),
        "poor_cheap": (income < 2.5) & (value < 120_000),
        "mismatch": (((income >= 6) & (value < 120_000))
                     | ((income < 2.5) & (value >= 300_000))),
    }


def build_summary(frame: pd.DataFrame) -> dict:
    """Число записей по ценовым уровням и сегментам."""
    tiers = pd.cut(frame["median_house_value"], VALUE_BINS,
                   labels=VALUE_LABELS, right=False).value_counts()
    summary = {label: int(tiers.get(label, 0)) for label in VALUE_LABELS}
    summary.update({name: int(mask.sum())
                    for name, mask in segment_masks(frame).items()})
    return summary


def shares(summary: dict, total: int) -> dict:
    """Доли сегментов в процентах с округлением до сотых."""
    return {k: round(c * 100 / total, 2) for k, c in summary.items()}


def run(path: str) -> dict:
    """Полный конвейер обработки данных."""
    frame = load_data(path)
    filled = fill_missing(frame, "total_bedrooms")
    summary = build_summary(frame)
    return {
        "rows": len(frame),
        "filled": filled,
        "income": describe_column(frame["median_income"]),
        "value": describe_column(frame["median_house_value"]),
        "outliers": {c: len(find_outliers(frame, c)) for c in OUTLIER_COLUMNS},
        "by_proximity": aggregate_by(frame, "ocean_proximity"),
        "by_age": aggregate_by(frame, age_group(frame)),
        "anomalies": count_anomalies(frame),
        "summary": summary,
        "shares": shares(summary, len(frame)),
    }


def main() -> None:
    """Точка входа: печатает результаты анализа."""
    path = sys.argv[1] if len(sys.argv) > 1 else "data/housing.csv"
    for name, value in run(path).items():
        print(name, value)


if __name__ == "__main__":
    main()
