"""Pure-pandas transforms. No network access here."""
import numpy as np
import pandas as pd

PPY = {"D": 52, "W": 52, "M": 12, "Q": 4}  # daily is resampled to weekly first


def to_working_freq(s: pd.Series, freq: str) -> pd.Series:
    """Daily -> weekly (Friday close); everything else unchanged."""
    s = s.dropna()
    if freq == "D":
        s = s.resample("W-FRI").last().dropna()
    return s


def yoy(s: pd.Series, freq: str) -> pd.Series:
    return s.pct_change(PPY[freq]) * 100


def annualized(s: pd.Series, months: int) -> pd.Series:
    return ((s / s.shift(months)) ** (12 / months) - 1) * 100


def apply(tf: str, frames: list, freq: str) -> pd.Series:
    """frames: list of already working-frequency series. Returns transformed series."""
    a = frames[0]
    if tf == "level":
        out = a
    elif tf == "yoy":
        out = yoy(a, freq)
    elif tf == "real_yoy":
        both = pd.concat(frames[:2], axis=1, join="inner").dropna()
        out = yoy(both.iloc[:, 0] / both.iloc[:, 1], freq)
    elif tf == "ann3":
        out = annualized(a, 3)
    elif tf == "ann6":
        out = annualized(a, 6)
    elif tf == "ma4":
        out = a.rolling(4).mean()
    elif tf == "ma3_yoy":
        out = yoy(a, freq).rolling(3).mean()
    elif tf == "ma12_yoy":
        out = yoy(a, freq).rolling(12).mean()
    elif tf == "avg_yoy":
        out = pd.concat([yoy(f, freq) for f in frames], axis=1).mean(axis=1, skipna=False)
    else:
        raise ValueError(f"unknown transform {tf}")
    return out.replace([np.inf, -np.inf], np.nan).dropna()


def stats(s: pd.Series) -> dict:
    """Current value, ~3-month change, trailing-10-year percentile and z-score."""
    s = s.dropna()
    if s.empty:
        return {}
    last_date = s.index[-1]
    cur = float(s.iloc[-1])
    prior = s[s.index <= last_date - pd.DateOffset(months=3)]
    chg3m = cur - float(prior.iloc[-1]) if len(prior) else None
    win = s[s.index > last_date - pd.DateOffset(years=10)]
    pct = float((win <= cur).mean() * 100) if len(win) >= 20 else None
    sd = float(win.std()) if len(win) >= 20 else 0.0
    z = (cur - float(win.mean())) / sd if sd > 0 else None
    return {"current": cur, "chg3m": chg3m, "pct10y": pct, "z10y": z,
            "asof": last_date.strftime("%Y-%m-%d")}


def regime(z) -> str:
    if z is None:
        return "n/a"
    if z >= 1.5:
        return "High"
    if z <= -1.5:
        return "Low"
    if z >= 0.75:
        return "Elevated"
    if z <= -0.75:
        return "Subdued"
    return "Normal"


def recession_spans(usrec: pd.Series) -> list:
    """0/1 monthly series -> [[start, end], ...] date strings."""
    r = usrec.dropna().astype(int)
    spans, start = [], None
    for d, v in r.items():
        if v == 1 and start is None:
            start = d
        if v == 0 and start is not None:
            spans.append([start.strftime("%Y-%m-%d"), d.strftime("%Y-%m-%d")])
            start = None
    if start is not None:
        spans.append([start.strftime("%Y-%m-%d"), r.index[-1].strftime("%Y-%m-%d")])
    return spans
