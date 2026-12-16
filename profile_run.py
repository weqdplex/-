"""Динамический анализ: cProfile, tracemalloc, line_profiler."""
import cProfile
import io
import json
import pstats
import time
import tracemalloc

import pandas as pd

import analyzer_v1 as v1
import analyzer_v2 as v2

BIG = "data/housing_big.csv"


def make_big(factor=10):
    base = pd.read_csv("data/housing.csv")
    pd.concat([base] * factor, ignore_index=True).to_csv(BIG, index=False)


def prof(func, name):
    pr = cProfile.Profile()
    pr.enable()
    func(BIG)
    pr.disable()
    buf = io.StringIO()
    pstats.Stats(pr, stream=buf).strip_dirs().sort_stats("cumulative").print_stats(12)
    open(f"reports/cprofile_{name}.txt", "w").write(buf.getvalue())


def measure(func):
    t = time.perf_counter()
    func(BIG)
    elapsed = time.perf_counter() - t
    tracemalloc.start()
    func(BIG)
    peak = tracemalloc.get_traced_memory()[1] / 1024 ** 2
    tracemalloc.stop()
    return round(elapsed, 3), round(peak, 1)


if __name__ == "__main__":
    make_big()
    prof(v1.run, "v1")
    prof(v2.run, "v2")
    res = {}
    for name, f in (("v1", v1.run), ("v2", v2.run)):
        runs = [measure(f) for _ in range(3)]
        res[name] = {"time_s": round(sum(r[0] for r in runs) / 3, 3),
                     "peak_mb": max(r[1] for r in runs)}
    res["rows"] = len(pd.read_csv(BIG))
    json.dump(res, open("reports/perf.json", "w"), indent=1)
    print(res)
