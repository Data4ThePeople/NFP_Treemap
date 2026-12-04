"""Numbers for the November 2026 reaction social copy (released 2026-12-04).

  PYTHONPATH=src .venv/bin/python tools/november_2026_numbers.py
  -> posts/november-2026-jobs-report/numbers/numbers.json

Current vintage: data/ces_observations.parquet (fetched 2026-12-04).
Prior vintage (for revisions): the PAYLOAD in dist/index.html at commit e7cf8b6,
the build of 2026-11-06.
"""
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from nfp_treemap import anomaly
from nfp_treemap.transform import month_index

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "posts" / "november-2026-jobs-report" / "numbers"
BASE, PREV = "2026-11", "2026-10"


def old_vintage():
    s = subprocess.run(["git", "show", "e7cf8b6:dist/index.html"], cwd=ROOT,
                       capture_output=True, text=True, check=True).stdout
    i = s.index("const PAYLOAD = ") + len("const PAYLOAD = ")
    p, _ = json.JSONDecoder().raw_decode(s[i:])
    labels = p["periodLabels"]
    out = {}
    for ind in p["industries"]:
        if ind["c"] == "00000000":
            lv = np.cumsum([x for x in ind["d"] if x is not None]) / 10
            out = dict(zip(labels[p["periodStart"]:p["periodStart"] + len(lv)], lv))
    return out


def main():
    ind = pd.DataFrame(json.load(open(ROOT / "data" / "industries.json"))["industries"]).set_index("code")
    obs = pd.read_parquet(ROOT / "data" / "ces_observations.parquet")
    w = obs.pivot(index="industry_code", columns="date", values="employees")
    col = lambda m: pd.Timestamp(m + "-01")
    chg = (w[col(BASE)] - w[col(PREV)]).round(1)
    ind = ind.join(chg.rename("chg"))
    k = lambda x: int(round(x * 1000))

    tot = lambda m, p: k(w.loc["00000000", col(m)] - w.loc["00000000", col(p)])
    old = old_vintage()
    old_chg = lambda m, p: int(round((old[m] - old[p]) * 1000))
    rev = {
        "2026-09": {"before": old_chg("2026-09", "2026-08"), "after": tot("2026-09", "2026-08")},
        "2026-10": {"before": old_chg("2026-10", "2026-09"), "after": tot("2026-10", "2026-09")},
    }
    rev_combined = sum(v["after"] - v["before"] for v in rev.values())

    def level(n):
        d = ind[(ind.level == n) & (~ind.composite)]
        have = d.dropna(subset=["chg"])
        rows = have.sort_values("chg")[["name", "chg"]]
        return {
            "n": len(d), "with_data": len(have), "up": int((have.chg > 0).sum()),
            "down": int((have.chg < 0).sum()), "flat": int((have.chg == 0).sum()),
            "top": [(nm, k(c)) for nm, c in rows[::-1].head(5).values],
            "bottom": [(nm, k(c)) for nm, c in rows.head(5).values],
        }

    # Anomaly scores, one-month horizon, for every series with a November value.
    idx = lambda lab: month_index(int(lab[:4]), int(lab[5:7]))
    series = {}
    for code, g in obs.groupby("industry_code"):
        series[code] = {idx(d.strftime("%Y-%m")): v for d, v in zip(g.date, g.employees)}
    have_nov = [c for c in series if idx(BASE) in series[c]]

    flagged = []
    for c in have_nov:
        sc = anomaly.score(series[c], idx(BASE), 1)
        if sc and sc.scored and sc.tier >= 1:
            flagged.append({"code": c, "name": ind.loc[c, "name"], "level": int(ind.loc[c, "level"]),
                            "composite": bool(ind.loc[c, "composite"]),
                            "change": k(sc.current), "z": round(sc.z, 2), "p": round(sc.p, 3),
                            "tier": sc.label, "typical": k(sc.median)})
    flagged.sort(key=lambda r: r["z"])

    # History: count unusual-tier increases and decreases per month, Jan 2013 to Oct 2026,
    # for the same series, months touching the pandemic span left out.
    hist = []
    for y in range(2013, 2027):
        for m in range(1, 13):
            lab = f"{y}-{m:02d}"
            if lab >= BASE:
                break
            t = idx(lab)
            up = dn = 0
            skip = False
            for c in have_nov:
                sc = anomaly.score(series[c], t, 1)
                if sc is None:
                    continue
                if sc.spans_disruption:
                    skip = True
                    break
                if sc.scored and sc.tier >= 1:
                    up += sc.z > 0
                    dn += sc.z < 0
            if not skip:
                hist.append({"month": lab, "up": int(up), "down": int(dn)})
    hdf = pd.DataFrame(hist)

    res = {
        "base": BASE,
        "total": tot(BASE, PREV),
        "revisions": rev, "revision_combined": rev_combined,
        "series_with_nov": len(have_nov),
        "levels": {n: level(n) for n in range(0, 6)},
        "flagged": flagged,
        "flagged_up": sum(r["z"] > 0 for r in flagged),
        "flagged_down": sum(r["z"] < 0 for r in flagged),
        "flagged_anomaly_tier": sum(r["tier"] == "anomaly" for r in flagged),
        "history_months": len(hdf),
        "history_median_up": float(hdf.up.median()), "history_median_down": float(hdf.down.median()),
        "history_last12": hist[-12:],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "numbers.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
