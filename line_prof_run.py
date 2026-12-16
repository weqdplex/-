"""Построчное профилирование узких мест версии 1 (line_profiler)."""
import io

from line_profiler import LineProfiler

import analyzer_v1 as v1

lp = LineProfiler()
load = lp(v1.load_data)
agg = lp(v1.aggregate_by_proximity)
rows = load("data/housing_big.csv")
agg(rows)
buf = io.StringIO()
lp.print_stats(stream=buf, output_unit=1e-3)
open("reports/line_profiler_v1.txt", "w").write(buf.getvalue())
