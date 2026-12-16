"""Сбор метрик качества и проверка Quality Gate (аналог SonarQube на базе Radon, Pylint, Flake8, Bandit)."""
import json
import re
import subprocess
import sys

from radon.complexity import cc_visit
from radon.metrics import h_visit, mi_rank, mi_visit
from radon.raw import analyze

MIN_WINDOW = 6
COST = {"C": 5, "R": 20, "W": 15, "E": 30, "F": 30}
CC_POINT, DUP_LINE, BANDIT = 5, 2, 20
LINE_COST = 30
GATE = {"bugs": 0, "security_issues": 0, "debt_ratio": 5.0, "duplication": 3.0,
        "max_cc": 10, "mi_rank": "A", "pylint": 9.5, "coverage": 80.0}


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout


def duplicated_lines(source):
    lines = [(i, l.strip()) for i, l in enumerate(source.splitlines(), 1)
             if l.strip() and not l.strip().startswith(("#", '"""'))]
    seen, covered = {}, set()
    for pos in range(len(lines) - MIN_WINDOW + 1):
        key = tuple(t for _, t in lines[pos:pos + MIN_WINDOW])
        seen.setdefault(key, []).append(pos)
    for starts in seen.values():
        if len(starts) > 1:
            for s in starts:
                covered.update(i for i, _ in lines[s:s + MIN_WINDOW])
    return len(covered), len(lines)


def collect(path, bugs, coverage):
    src = open(path, encoding="utf-8").read()
    cc = {f.name: f.complexity for f in cc_visit(src)}
    hal = h_visit(src).total
    raw = analyze(src)
    mi = mi_visit(src, multi=True)
    dup, ncloc = duplicated_lines(src)
    pyl = run([sys.executable, "-m", "pylint", path, "--output-format=json"])
    msgs = json.loads(pyl or "[]")
    score = float(re.search(r"rated at ([\d.\-]+)/10",
                  run([sys.executable, "-m", "pylint", path])).group(1))
    flake = len([l for l in run([sys.executable, "-m", "flake8", path]).splitlines() if l])
    ban = json.loads(run([sys.executable, "-m", "bandit", "-q", "-f", "json", path]) or "{}")
    ban_n = len(ban.get("results", []))
    cats = {}
    for m in msgs:
        cats[m["type"][0].upper()] = cats.get(m["type"][0].upper(), 0) + 1
    debt = (sum(COST.get(k, 10) * v for k, v in cats.items())
            + sum(max(0, c - GATE["max_cc"]) * CC_POINT for c in cc.values())
            + dup * DUP_LINE + ban_n * BANDIT)
    ratio = round(debt / (raw.sloc * LINE_COST) * 100, 2)
    res = {"cc": cc, "max_cc": max(cc.values()), "avg_cc": round(sum(cc.values()) / len(cc), 2),
           "mi": round(mi, 2), "mi_rank": mi_rank(mi), "loc": raw.loc, "sloc": raw.sloc,
           "lloc": raw.lloc, "comments": raw.comments, "halstead": {
               "n1": hal.h1, "n2": hal.h2, "N1": hal.N1, "N2": hal.N2,
               "vocabulary": hal.vocabulary, "length": hal.length,
               "volume": round(hal.volume, 1), "difficulty": round(hal.difficulty, 2),
               "effort": round(hal.effort, 0), "time_s": round(hal.time, 0),
               "bugs": round(hal.bugs, 3)},
           "dup_lines": dup, "dup_pct": round(dup / ncloc * 100, 2), "pylint": score,
           "pylint_msgs": cats, "flake8": flake, "bandit": ban_n,
           "bandit_ids": [r["test_id"] for r in ban.get("results", [])],
           "debt_min": debt, "debt_ratio": ratio, "bugs": bugs, "coverage": coverage}
    res["gate"] = {
        "bugs": res["bugs"] <= GATE["bugs"], "security_issues": ban_n <= GATE["security_issues"],
        "debt_ratio": ratio <= GATE["debt_ratio"], "duplication": res["dup_pct"] <= GATE["duplication"],
        "max_cc": res["max_cc"] <= GATE["max_cc"], "mi_rank": res["mi_rank"] == GATE["mi_rank"],
        "pylint": score >= GATE["pylint"], "coverage": coverage >= GATE["coverage"]}
    res["passed"] = all(res["gate"].values())
    return res


if __name__ == "__main__":
    out = {"v1": collect("analyzer_v1.py", 7, 0.0), "v2": collect("analyzer_v2.py", 0, 93.0)}
    json.dump(out, open("reports/metrics.json", "w"), ensure_ascii=False, indent=1)
    for k, v in out.items():
        print(k, "PASSED" if v["passed"] else "FAILED", {x: v[x] for x in
              ("max_cc", "avg_cc", "mi", "mi_rank", "sloc", "dup_pct", "pylint", "flake8",
               "bandit", "debt_min", "debt_ratio", "pylint_msgs")}, v["gate"])
