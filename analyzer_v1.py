"""Версия 1: анализ набора данных California Housing (исходная реализация)."""
import csv
import sys


def load_data(path):
    assert path.endswith(".csv")
    f = open(path, encoding="utf-8")
    reader = csv.DictReader(f)
    rows = []
    for r in reader:
        row = {}
        for k in r:
            if k == "ocean_proximity":
                row[k] = r[k]
            else:
                if r[k] == "":
                    row[k] = None
                else:
                    row[k] = float(r[k])
        rows.append(row)
    return rows


def fill_missing_bedrooms(rows):
    total = 0
    for r in rows:
        if r["total_bedrooms"] is not None:
            total = total + r["total_bedrooms"]
    mean_value = total / len(rows)
    count = 0
    for r in rows:
        if r["total_bedrooms"] is None:
            r["total_bedrooms"] = mean_value
            count = count + 1
    return count


def compute_median(values):
    n = len(values)
    if n == 0:
        return None
    if n % 2 == 1:
        return values[n // 2]
    else:
        return (values[n // 2] + values[n // 2 + 1]) / 2


def stats_income(rows):
    values = []
    for r in rows:
        if r["median_income"] is not None:
            values.append(r["median_income"])
    total = 0
    for v in values:
        total = total + v
    mean = total / len(values)
    median = compute_median(values)
    mn = values[0]
    mx = values[0]
    for v in values:
        if v < mn:
            mn = v
        if v > mx:
            mx = v
    return {"mean": mean, "median": median, "min": mn, "max": mx}


def stats_value(rows):
    values = []
    for r in rows:
        if r["median_house_value"] is not None:
            values.append(r["median_house_value"])
    total = 0
    for v in values:
        total = total + v
    mean = total / len(values)
    median = compute_median(values)
    mn = values[0]
    mx = values[0]
    for v in values:
        if v < mn:
            mn = v
        if v > mx:
            mx = v
    return {"mean": mean, "median": median, "min": mn, "max": mx}


def find_outliers_income(rows):
    values = []
    for r in rows:
        if r["median_income"] is not None:
            values.append(r["median_income"])
    values.sort()
    n = len(values)
    q1 = values[n // 4]
    q3 = values[(3 * n) // 4]
    iqr = q3 - q1
    low = q1 - 1.5 * iqr
    high = q3 + 1.5 * iqr
    result = []
    for r in rows:
        if r["median_income"] is not None:
            if r["median_income"] < low or r["median_income"] > high:
                result.append(r)
    return result


def find_outliers_rooms(rows):
    values = []
    for r in rows:
        if r["total_rooms"] is not None:
            values.append(r["total_rooms"])
    values.sort()
    n = len(values)
    q1 = values[n // 4]
    q3 = values[(3 * n) // 4]
    iqr = q3 - q1
    low = q1 - 1.5 * iqr
    high = q3 + 1.5 * iqr
    result = []
    for r in rows:
        if r["total_rooms"] is not None:
            if r["total_rooms"] < low or r["total_rooms"] > high:
                result.append(r)
    return result


def find_outliers_population(rows):
    values = []
    for r in rows:
        if r["population"] is not None:
            values.append(r["population"])
    values.sort()
    n = len(values)
    q1 = values[n // 4]
    q3 = values[(3 * n) // 4]
    iqr = q3 - q1
    low = q1 - 1.5 * iqr
    high = q3 + 1.5 * iqr
    result = []
    for r in rows:
        if r["population"] is not None:
            if r["total_rooms"] < low or r["total_rooms"] > high:
                result.append(r)
    return result


def aggregate_by_proximity(rows):
    stats = {}
    for r in rows:
        key = r["ocean_proximity"]
        if key not in stats:
            stats[key] = {"count": 0, "sum_value": 0, "min_value": 0,
                          "max_value": 0, "sum_income": 0}
        stats[key]["count"] += 1
        if r["median_house_value"] is not None:
            stats[key]["sum_value"] += r["median_house_value"]
            if r["median_house_value"] < stats[key]["min_value"]:
                stats[key]["min_value"] = r["median_house_value"]
            if r["median_house_value"] > stats[key]["max_value"]:
                stats[key]["max_value"] = r["median_house_value"]
        if r["median_income"] is not None:
            stats[key]["sum_income"] += r["median_income"]
    for key in stats:
        stats[key]["avg_value"] = stats[key]["sum_value"] / stats[key]["count"]
        stats[key]["avg_income"] = stats[key]["sum_income"] / stats[key]["count"]
    return stats


def aggregate_by_age_group(rows):
    stats = {}
    for r in rows:
        age = r["housing_median_age"]
        if age < 10:
            key = "new"
        elif age < 25:
            key = "middle"
        elif age < 40:
            key = "old"
        else:
            key = "very_old"
        if key not in stats:
            stats[key] = {"count": 0, "sum_value": 0, "min_value": 0,
                          "max_value": 0, "sum_income": 0}
        stats[key]["count"] += 1
        if r["median_house_value"] is not None:
            stats[key]["sum_value"] += r["median_house_value"]
            if r["median_house_value"] < stats[key]["min_value"]:
                stats[key]["min_value"] = r["median_house_value"]
            if r["median_house_value"] > stats[key]["max_value"]:
                stats[key]["max_value"] = r["median_house_value"]
        if r["median_income"] is not None:
            stats[key]["sum_income"] += r["median_income"]
    for key in stats:
        stats[key]["avg_value"] = stats[key]["sum_value"] / stats[key]["count"]
        stats[key]["avg_income"] = stats[key]["sum_income"] / stats[key]["count"]
    return stats


def count_anomalies(rows):
    cnt = {"age_capped": 0, "value_capped": 0, "bedrooms_gt_rooms": 0}
    for r in rows:
        if r["housing_median_age"] > 52:
            cnt["age_capped"] += 1
        if r["median_house_value"] > 500001:
            cnt["value_capped"] += 1
        if r["total_bedrooms"] > r["total_rooms"]:
            cnt["bedrooms_gt_rooms"] += 1
    return cnt


def build_summary(rows):
    summary = {"low": 0, "mid": 0, "high": 0, "top": 0,
               "old_low": 0, "old_high": 0, "new_low": 0, "new_high": 0,
               "rich_expensive": 0, "poor_cheap": 0, "mismatch": 0}
    for r in rows:
        v = r["median_house_value"]
        a = r["housing_median_age"]
        inc = r["median_income"]
        if v is None:
            continue
        if v < 100000:
            summary["low"] += 1
        elif v < 250000:
            summary["mid"] += 1
        elif v < 400000:
            summary["high"] += 1
        else:
            summary["top"] += 1
        if a is not None:
            if a >= 30:
                if v < 150000:
                    summary["old_low"] += 1
                else:
                    summary["old_high"] += 1
            else:
                if v < 150000:
                    summary["new_low"] += 1
                else:
                    summary["new_high"] += 1
        if inc is not None:
            if inc >= 6 and v >= 300000:
                summary["rich_expensive"] += 1
            elif inc < 2.5 and v < 120000:
                summary["poor_cheap"] += 1
            elif (inc >= 6 and v < 120000) or (inc < 2.5 and v >= 300000):
                summary["mismatch"] += 1
    return summary


def shares(summary, total):
    result = {}
    for key in summary:
        result[key] = summary[key] * 100 // total
    return result


def run(path):
    rows = load_data(path)
    filled = fill_missing_bedrooms(rows)
    result = {
        "rows": len(rows),
        "filled": filled,
        "income": stats_income(rows),
        "value": stats_value(rows),
        "outliers_income": len(find_outliers_income(rows)),
        "outliers_rooms": len(find_outliers_rooms(rows)),
        "outliers_population": len(find_outliers_population(rows)),
        "by_proximity": aggregate_by_proximity(rows),
        "by_age": aggregate_by_age_group(rows),
        "anomalies": count_anomalies(rows),
    }
    summary = build_summary(rows)
    result["summary"] = summary
    result["shares"] = shares(summary, len(rows))
    return result


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "data/housing.csv"
    res = run(path)
    print("Строк:", res["rows"], "заполнено пропусков:", res["filled"])
    print("Доход:", res["income"])
    print("Стоимость:", res["value"])
    print("Выбросы (доход):", res["outliers_income"])
    print("Выбросы (комнаты):", res["outliers_rooms"])
    print("Выбросы (население):", res["outliers_population"])
    for key in res["by_proximity"]:
        print("Близость к океану", key, res["by_proximity"][key])
    for key in res["by_age"]:
        print("Возрастная группа", key, res["by_age"][key])
    print("Аномалии:", res["anomalies"])
    print("Сегменты:", res["summary"])
    print("Доли, %:", res["shares"])


if __name__ == "__main__":
    main()
