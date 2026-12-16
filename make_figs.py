import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch
from PIL import Image, ImageDraw, ImageFont

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
M = json.load(open("reports/metrics.json"))
P = json.load(open("reports/perf.json"))
C1, C2 = "#c0504d", "#4f81bd"


def term(src, out, title, maxl=None, lines=None):
    text = open(src, encoding="utf-8").read().splitlines() if src else lines
    if maxl:
        text = text[:maxl]
    text = [l.replace("\t", "    ")[:120] for l in text]
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 15)
    w = max(len(l) for l in text) * 9 + 40
    h = len(text) * 20 + 70
    img = Image.new("RGB", (max(w, 600), h), "#1e1e1e")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, img.width, 28], fill="#3c3c3c")
    d.text((12, 5), title, fill="#dddddd", font=font)
    for i, l in enumerate(text):
        d.text((16, 42 + i * 20), l, fill="#d4d4d4", font=font)
    img.save(out)


term("reports/radon_cc_v1.txt", "fig/radon_cc_v1.png", "$ radon cc -s -a analyzer_v1.py")
term("reports/radon_cc_v2.txt", "fig/radon_cc_v2.png", "$ radon cc -s -a analyzer_v2.py")
term("reports/pytest_v1.txt", "fig/pytest_v1.png", "$ pytest tests/test_v1_defects.py")
term("reports/pytest_v2.txt", "fig/pytest_v2.png", "$ pytest tests/test_analyzer.py --cov=analyzer_v2")
term("reports/cprofile_v1.txt", "fig/cprofile_v1.png", "cProfile: analyzer_v1.run (206 400 строк)")
term("reports/cprofile_v2.txt", "fig/cprofile_v2.png", "cProfile: analyzer_v2.run (206 400 строк)", maxl=22)
term("reports/line_profiler_v1.txt", "fig/line_prof.png", "line_profiler: load_data, aggregate_by_proximity", maxl=24)
term("reports/pylint_v1_head.txt", "fig/pylint_v1.png", "$ pylint analyzer_v1.py")
term("reports/bandit_v1.txt", "fig/bandit_v1.png", "$ bandit analyzer_v1.py")

a = json.load(open("reports/audit_before.json"))
lines = ["$ pip-audit -r requirements_initial.txt --no-deps --disable-pip",
         "Found 109 known vulnerabilities in 5 packages", "",
         "Name        Version   Уязвимостей  Уникальных ID  Исправлено в", "-" * 62]
for dep in a["dependencies"]:
    v = dep.get("vulns", [])
    if v:
        fx = sorted({f for x in v for f in x.get("fix_versions", [])})
        lines.append(f"{dep['name']:<11} {dep['version']:<9} {len(v):<12} {len({x['id'] for x in v}):<14} {fx[-1]}")
    else:
        lines.append(f"{dep['name']:<11} {dep['version']:<9} 0")
term(None, "fig/audit_before.png", "pip-audit: исходные зависимости", lines=lines)
term(None, "fig/audit_after.png", "pip-audit: обновлённые зависимости",
     lines=["$ pip-audit -r requirements.txt --no-deps --disable-pip", "No known vulnerabilities found"])

# CC before/after
fig, ax = plt.subplots(1, 2, figsize=(11, 4.6), sharex=False)
for a_, key, col, t in ((ax[0], "v1", C1, "Версия 1"), (ax[1], "v2", C2, "Версия 2")):
    cc = dict(sorted(M[key]["cc"].items(), key=lambda x: x[1]))
    a_.barh(list(cc), list(cc.values()), color=col)
    a_.axvline(10, color="black", ls="--", lw=1)
    a_.set_xlim(0, 21); a_.set_title(t); a_.set_xlabel("Цикломатическая сложность")
    for i, v in enumerate(cc.values()):
        a_.text(v + 0.2, i, str(v), va="center", fontsize=9)
plt.tight_layout(); plt.savefig("fig/cc_compare.png", dpi=170); plt.close()

# metrics panel
fig, ax = plt.subplots(2, 3, figsize=(11, 6.2))
items = [("max_cc", "Макс. цикломатическая сложность", 10), ("mi", "Индекс сопровождаемости (MI)", None),
         ("dup_pct", "Дублирование кода, %", 3), ("debt_ratio", "Доля технического долга, %", 5),
         ("debt_min", "Технический долг, мин", None), ("pylint", "Оценка Pylint (из 10)", 9.5)]
for a_, (k, t, thr) in zip(ax.flat, items):
    vals = [M["v1"][k], M["v2"][k]]
    a_.bar(["Версия 1", "Версия 2"], vals, color=[C1, C2], width=0.55)
    if thr is not None:
        a_.axhline(thr, color="black", ls="--", lw=1)
    a_.set_title(t, fontsize=10)
    for i, v in enumerate(vals):
        a_.text(i, v, f"{v:g}", ha="center", va="bottom", fontsize=10)
    a_.set_ylim(0, max(vals) * 1.25 + 0.1)
plt.tight_layout(); plt.savefig("fig/metrics_panel.png", dpi=170); plt.close()

# halstead
fig, ax = plt.subplots(1, 3, figsize=(11, 3.6))
for a_, (k, t) in zip(ax, (("volume", "Объём V"), ("difficulty", "Сложность D"), ("effort", "Трудоёмкость E"))):
    vals = [M["v1"]["halstead"][k], M["v2"]["halstead"][k]]
    a_.bar(["Версия 1", "Версия 2"], vals, color=[C1, C2], width=0.55)
    a_.set_title(t)
    for i, v in enumerate(vals):
        a_.text(i, v, f"{v:,.0f}".replace(",", " ") if k != "difficulty" else f"{v:.1f}", ha="center", va="bottom", fontsize=10)
    a_.set_ylim(0, max(vals) * 1.2)
plt.tight_layout(); plt.savefig("fig/halstead.png", dpi=170); plt.close()

# perf
fig, ax = plt.subplots(1, 2, figsize=(9, 3.6))
for a_, (k, t, u) in zip(ax, (("time_s", "Время выполнения", "с"), ("peak_mb", "Пиковое потребление памяти", "МБ"))):
    vals = [P["v1"][k], P["v2"][k]]
    a_.bar(["Версия 1", "Версия 2"], vals, color=[C1, C2], width=0.55)
    a_.set_title(f"{t}, {u}")
    for i, v in enumerate(vals):
        a_.text(i, v, f"{v:g}", ha="center", va="bottom")
    a_.set_ylim(0, max(vals) * 1.2)
plt.tight_layout(); plt.savefig("fig/perf.png", dpi=170); plt.close()

# dataset
d = pd.read_csv("data/housing.csv")
fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
ax[0].hist(d.median_income, bins=50, color=C2); ax[0].set_title("Медианный доход (median_income)")
ax[1].hist(d.median_house_value, bins=60, color=C1); ax[1].set_title("Стоимость жилья (median_house_value)")
ax[1].annotate("«потолок» 500001", xy=(500001, 960), xytext=(280000, 900),
               arrowprops=dict(arrowstyle="->"))
for a_ in ax: a_.set_ylabel("Число записей")
plt.tight_layout(); plt.savefig("fig/dataset.png", dpi=170); plt.close()

# process scheme
fig, ax = plt.subplots(figsize=(11, 2.8)); ax.axis("off"); ax.set_xlim(0, 11); ax.set_ylim(0, 2.8)
steps = ["Разработка\nверсии 1", "Статический\nанализ", "Ревью кода\nи тесты", "Рефакторинг\n(версия 2)", "Профилирова-\nние", "Аудит\nзависимостей"]
for i, s in enumerate(steps):
    x = 0.15 + i * 1.8
    ax.add_patch(FancyBboxPatch((x, 0.8), 1.5, 1.2, boxstyle="round,pad=0.05", fc="#dbe5f1", ec="#366092"))
    ax.text(x + 0.75, 1.4, s, ha="center", va="center", fontsize=10)
    if i < 5:
        ax.annotate("", xy=(x + 1.78, 1.4), xytext=(x + 1.55, 1.4), arrowprops=dict(arrowstyle="->"))
ax.text(5.5, 0.35, "Метрики фиксируются «до» и «после» на каждом этапе", ha="center", fontsize=10, style="italic")
plt.savefig("fig/process.png", dpi=170, bbox_inches="tight"); plt.close()
print("ok")
