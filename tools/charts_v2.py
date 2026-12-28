"""The three drawn charts in posts/september-2026-jobs-report, redrawn in the new site design (December 28, 2026).

Follows ~/.claude/d4tp-process/CHARTS.md, "Rebuilding an older chart": only the look changes. The numbers are the
ones september_2026_charts.py saved in numbers/*.csv on October 4, 2026, so later BLS revisions do not get in.
data/ces_observations.parquet has moved on since and is not used. Pictures 02 and 04 are screenshots of the
explorer and are not drawn here.

Each chart writes a PNG, a CSV (date, value, series) and a .meta.json to images/v2/.

Run: .venv/bin/python tools/charts_v2.py
"""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path.home() / ".claude" / "d4tp-process"))
import d4tp_chart_style as d4  # noqa: E402

POST = Path(__file__).resolve().parents[1] / "posts" / "september-2026-jobs-report"
NUM, OUT = POST / "numbers", POST / "images" / "v2"
METHOD = "https://github.com/Data4ThePeople/NFP_Treemap"
BLUE, ORANGE = d4.SERIES[:2]
BLUE_TEXT, ORANGE_TEXT = d4.SERIES_TEXT[:2]
BOLD = {"fontweight": "semibold"}
CES = "BLS Current Employment Statistics, seasonally adjusted, as of October 2, 2026"
QCEW = "BLS Quarterly Census of Employment and Wages, 2025"
US_PAY = 78720      # average pay across all U.S. industries, 2025, as printed on the first version of chart 05
d4.use()


def read(name):
    with open(NUM / name, newline="") as fh:
        return list(csv.DictReader(fh))


def out(fig, stem, rows, **meta):
    OUT.mkdir(parents=True, exist_ok=True)
    d4.save(fig, OUT / f"{stem}.png")
    plt.close(fig)
    with open(OUT / f"{stem}.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["date", "value", "series"])
        w.writerows(rows)
    d4.write_meta(OUT / stem, method_link=METHOD, **meta)


def words_above(ax, items, y=1.03):
    for text, color, x in items:
        ax.annotate(text, (x, y), xycoords="axes fraction", fontsize=d4.TICK_PT, color=color, va="bottom",
                    annotation_clip=False, **BOLD)


def signed(v):
    return f"{v:+,.0f}k".replace("-", "−")


def margin():
    t = read("01-margin-of-error.csv")
    fig, ax = d4.figure(1600, 1200)
    rows = []
    for i, r in enumerate(t):
        v, lo, hi = float(r["change"]), float(r["low"]), float(r["high"])
        c = BLUE if r["range_all_gains"] == "True" else ORANGE
        ax.vlines(i, lo, hi, color=c, lw=9, alpha=0.4, zorder=2)
        ax.plot(i, v, "o", ms=12, color=c, mec=d4.BG, mew=1.5, zorder=4)
        ax.annotate(signed(v), (i, hi if v >= 0 else lo), xytext=(0, 7 if v >= 0 else -7), textcoords="offset points",
                    ha="center", va="bottom" if v >= 0 else "top", fontsize=d4.NOTE_PT, zorder=5,
                    bbox=dict(fc=d4.BG, ec="none", pad=1), **BOLD)
        rows += [(r["month"], v, "Change in jobs, thousands"), (r["month"], lo, "Low end of 90% range"),
                 (r["month"], hi, "High end of 90% range")]
    d4.zero_line(ax)
    names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    ax.set_xticks(range(len(t)), [names[int(r["month"][5:]) - 1] + (f"\n{r['month'][:4]}" if i == 0 or r["month"][5:] == "01" else "")
                                  for i, r in enumerate(t)])
    ax.set_xlim(-0.6, len(t) - 0.4)
    ax.set_ylim(-340, 400)
    ticks = [-300, -200, -100, 0, 100, 200, 300]
    ax.set_yticks(ticks, ["0" if v == 0 else signed(v) for v in ticks])
    words_above(ax, [("Range is all gains", BLUE_TEXT, 0), ("Range includes losses", ORANGE_TEXT, 0.31)])
    out(fig, "01-margin-of-error", rows, data_through="2026-09-30", cadence="monthly", source=CES + "; BLS technical note",
        title="Only 4 of the last 12 months clearly added jobs",
        caption="Monthly change in U.S. nonfarm payroll jobs, with the BLS 90% range of plus or minus 122,000. September is the first estimate.",
        alt="Dot chart of the monthly change in U.S. nonfarm payroll jobs from October 2025 to September 2026, each with a bar showing "
            "the BLS 90% range of plus or minus 122,000. Only four months, January, March, April and August, have a range that is all "
            "gains. In October and February the whole range is losses, and in the other six it crosses zero. September shows +29,000, "
            "with a range from -93,000 to +151,000.")


def bars(ax, names, vals, colors, labels, room):
    y = range(len(vals))
    ax.barh(y, vals, height=0.62, color=colors, zorder=2)
    for i, (v, lab) in enumerate(zip(vals, labels)):
        ax.annotate(lab, (v, i), xytext=(7, 0), textcoords="offset points", va="center", fontsize=d4.TICK_PT, **BOLD)
    ax.set_yticks(y, names)
    ax.tick_params(axis="y", labelcolor=d4.TEXT, length=0)
    ax.invert_yaxis()
    ax.set_xlim(0, max(vals) * room)
    ax.set_xticks([])
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)


def pay():
    t = read("03-pay.csv")
    vals = [int(r["avg_annual_pay"]) for r in t]
    wrap = {"The two industries combined": "The two industries\ncombined", "Local government, education": "Local government,\neducation",
            "Food services and drinking places": "Food services and\ndrinking places"}
    fig, ax = d4.figure(1600, 900)
    bars(ax, [wrap.get(r["group"], r["group"]) for r in t], vals,
         [BLUE if r["group"] == "All other industries" else ORANGE for r in t], [f"${v:,}" for v in vals], 1.18)
    words_above(ax, [("Led August's gains", ORANGE_TEXT, 0), ("Everyone else", BLUE_TEXT, 0.41)])
    out(fig, "03-pay", [(2025, v, r["group"]) for r, v in zip(t, vals)], data_through="2025-12-31", cadence="yearly", source=QCEW,
        title="August's top two gainers pay about half what others pay",
        caption="Average annual pay per job in 2025.",
        alt="Bar chart of average annual pay per job in 2025. Food services and drinking places, $28,503. Local government education, "
            "$62,024. The two industries combined, $41,777. All other industries, $84,226.")


def health():
    t = read("05-health-care-growth-and-pay.csv")
    jobs, wage = [float(r["jobs_added_3yr_thousands"]) for r in t], [int(r["avg_annual_pay_2025"]) for r in t]
    wrap = {"Services for the elderly and persons with disabilities": "Services for the elderly and\npersons with disabilities",
            "General medical and surgical hospitals": "General medical and\nsurgical hospitals",
            "Offices of other health practitioners": "Offices of other\nhealth practitioners",
            "Assisted living and retirement communities": "Assisted living and\nretirement communities"}
    fig, ax = d4.figure(1600, 1400)
    bars(ax, [wrap.get(r["industry"], r["industry"]) for r in t], jobs, [ORANGE if p < US_PAY else BLUE for p in wage],
         [f"+{j * 1000:,.0f}" for j in jobs], 1.9)
    for i, p in enumerate(wage):
        ax.annotate(f"${p:,}", (1, i), xycoords=("axes fraction", "data"), ha="right", va="center", fontsize=d4.TICK_PT)
    ax.annotate("Average\npay, 2025", (1, 1.0), xycoords="axes fraction", ha="right", va="bottom", fontsize=d4.NOTE_PT,
                color=d4.TEXT_MUTED)
    ax.annotate("Jobs added", (0, 1.0), xycoords="axes fraction", va="bottom", fontsize=d4.NOTE_PT, color=d4.TEXT_MUTED)
    words_above(ax, [("Pays below $78,720", ORANGE_TEXT, -0.55), ("Pays above $78,720", BLUE_TEXT, 0.02)], y=1.11)
    out(fig, "05-health-care-growth-and-pay",
        [("2023-08 to 2026-08", j, f"{r['industry']}, jobs added, thousands") for r, j in zip(t, jobs)]
        + [(2025, p, f"{r['industry']}, average annual pay") for r, p in zip(t, wage)],
        data_through="2026-08-31", cadence="monthly", source=f"{CES}; {QCEW}, private employers",
        title="Health care's biggest job gains and what they pay",
        caption="Jobs added, August 2023 to August 2026, in the largest health care and social assistance industries. "
                "The U.S. average pay across all industries was $78,720.",
        alt="Bar chart of jobs added from August 2023 to August 2026 in the largest health care and social assistance industries, with "
            "2025 average pay. Services for the elderly and persons with disabilities added 660,200 jobs and pays $29,017. General "
            "hospitals added 417,300 ($86,861). Home health care added 262,100 ($41,910). Offices of physicians added 148,100 ($115,556).")


if __name__ == "__main__":
    margin()
    pay()
    health()
