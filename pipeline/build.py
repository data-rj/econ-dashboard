"""Fetch FRED data, apply transforms, write site/data/data.json.

    FRED_API_KEY=... python pipeline/build.py            # real data
    python pipeline/build.py --synthetic                 # offline test data
"""
import argparse
import json
import os
import sys
import time
import zlib
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from catalog import LENSES, PANELS, SERIES  # noqa: E402
import transforms as tx  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "data" / "data.json"
FETCH_START = "1985-01-01"   # extra history so YoY / 10y windows are valid from CHART_START
CHART_START = "1990-01-01"
RECENT_DAYS = 7
FRED = "https://api.stlouisfed.org/fred"


# ------------------------------------------------------------------ FRED
def fred_get(path, params, key, tries=4):
    import requests
    p = dict(params, api_key=key, file_type="json")
    for i in range(tries):
        try:
            r = requests.get(f"{FRED}/{path}", params=p, timeout=30)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(2 ** i)
                continue
            raise RuntimeError(f"{path} {params.get('series_id')}: HTTP {r.status_code} {r.text[:120]}")
        except requests.RequestException:
            time.sleep(2 ** i)
    raise RuntimeError(f"{path} {params.get('series_id')}: failed after {tries} tries")


def fetch_series(sid, key):
    obs = fred_get("series/observations", {"series_id": sid, "observation_start": FETCH_START}, key)
    meta = fred_get("series", {"series_id": sid}, key)["seriess"][0]
    df = pd.DataFrame(obs["observations"])
    s = pd.Series(pd.to_numeric(df["value"], errors="coerce").values,
                  index=pd.to_datetime(df["date"]), name=sid).dropna()
    upd = pd.to_datetime(meta["last_updated"][:19])
    return s, {"title": meta["title"], "units": meta.get("units_short", ""), "updated": upd}


# ------------------------------------------------------------------ synthetic
REC = [("1990-07-01", "1991-03-01"), ("2001-03-01", "2001-11-01"),
       ("2007-12-01", "2009-06-01"), ("2020-02-01", "2020-04-01")]


def synth_series(sid):
    meta = SERIES[sid]
    freq = meta["freq"]
    rng = np.random.default_rng(zlib.crc32(sid.encode()))
    end = pd.Timestamp.today().normalize()
    alias = {"D": "B", "W": "W-FRI", "M": "MS", "Q": "QS"}[freq]
    idx = pd.date_range(FETCH_START, end, freq=alias)
    kind, base, vol = meta["syn"]
    n = len(idx)
    if kind == "rec":
        v = np.zeros(n)
        for a, b in REC:
            v[(idx >= a) & (idx <= b)] = 1
    elif kind == "log":
        v = base * np.exp(np.cumsum(rng.normal(vol * 0.8, vol, n)) - np.arange(n) * 0)
        v = v / v[-1] * base * 1.0
    else:
        x = np.zeros(n)
        for i in range(1, n):
            x[i] = 0.97 * x[i - 1] + rng.normal(0, vol)
        v = base + x
        if sid == "SAHMREALTIME":
            v = np.abs(v)
    s = pd.Series(v, index=idx, name=sid)
    return s, {"title": sid + " (synthetic)", "units": "",
               "updated": pd.Timestamp.now() - pd.Timedelta(days=int(rng.integers(0, 20)))}


# ------------------------------------------------------------------ build
def clean(v, nd=4):
    return None if v is None or (isinstance(v, float) and not np.isfinite(v)) else round(float(v), nd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic", action="store_true")
    args = ap.parse_args()

    key = os.environ.get("FRED_API_KEY", "")
    if not args.synthetic and not key:
        sys.exit("FRED_API_KEY not set (use --synthetic for offline test data)")

    raw, meta, failed = {}, {}, []
    for sid in SERIES:
        try:
            raw[sid], meta[sid] = synth_series(sid) if args.synthetic else fetch_series(sid, key)
            print(f"ok   {sid:18s} {len(raw[sid]):6d} obs  last {raw[sid].index[-1].date()}")
        except Exception as e:  # keep going; report at end
            failed.append(sid)
            print(f"FAIL {sid}: {e}", file=sys.stderr)

    work = {sid: tx.to_working_freq(s, SERIES[sid]["freq"]) for sid, s in raw.items() if sid != "USREC"}
    now = pd.Timestamp.now()
    panels_out, summary = [], []

    for p in PANELS:
        traces, headline, updated = [], None, []
        for t in p["traces"]:
            if any(sid not in work for sid in t["series"]):
                continue
            freq = SERIES[t["series"][0]]["freq"]
            freq = "W" if freq == "D" else freq
            s = tx.apply(t["tf"], [work[sid] for sid in t["series"]], freq)
            s_plot = s[s.index >= CHART_START]
            updated += [meta[sid]["updated"] for sid in t["series"]]
            traces.append({"label": t["label"], "axis": t["axis"], "dash": t["dash"],
                           "x": [d.strftime("%Y-%m-%d") for d in s_plot.index],
                           "y": [clean(v) for v in s_plot.values]})
            if t["headline"]:
                headline = (s, t)
        if not traces:
            continue
        panel = {k: p[k] for k in ("id", "lens", "title", "units", "note") if k in p}
        panel.update({k: p.get(k) for k in ("units2", "hlines", "hlines2", "momentum")})
        last_upd = max(updated) if updated else None
        panel["updated"] = last_upd.strftime("%Y-%m-%d") if last_upd is not None else None
        panel["recent"] = bool(last_upd is not None and (now - last_upd).days < RECENT_DAYS)
        panel["traces"] = traces
        panels_out.append(panel)

        if headline is not None:
            s, t = headline
            st = tx.stats(s)
            row = {"panel": p["id"], "lens": p["lens"], "label": p["title"], "series": t["label"],
                   "units": p["units"], "current": clean(st.get("current")),
                   "chg3m": clean(st.get("chg3m")), "pct10y": clean(st.get("pct10y"), 1),
                   "z10y": clean(st.get("z10y"), 2), "regime": tx.regime(st.get("z10y")),
                   "asof": st.get("asof"), "recent": panel["recent"]}
            if p.get("momentum"):  # accelerating vs slowing from the 3/12 vs 12/12 pair
                a = tx.apply("ma3_yoy", [work[t["series"][0]]], SERIES[t["series"][0]]["freq"])
                b = tx.apply("ma12_yoy", [work[t["series"][0]]], SERIES[t["series"][0]]["freq"])
                row["phase"] = "Accelerating" if a.iloc[-1] > b.iloc[-1] else "Slowing"
            summary.append(row)

    recessions = tx.recession_spans(raw["USREC"]) if "USREC" in raw else []
    out = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "synthetic": bool(args.synthetic), "failed_series": failed,
           "lenses": LENSES, "panels": panels_out, "summary": summary, "recessions": recessions}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, separators=(",", ":")))
    print(f"wrote {OUT} ({OUT.stat().st_size/1e6:.2f} MB), {len(panels_out)} panels, {len(failed)} failed")
    if len(failed) > 3:
        sys.exit("too many failed series; not publishing")


if __name__ == "__main__":
    main()
