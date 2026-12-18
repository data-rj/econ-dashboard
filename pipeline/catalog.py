"""Series and panel catalog for the static macro dashboard.

SERIES   : every FRED series the pipeline pulls (frequency, and synthetic-data
           parameters used only by --synthetic offline testing).
PANELS   : one entry per chart card on the site, grouped into four lenses.

Transform keys (applied in transforms.py):
  level     raw series
  yoy       year-over-year % change
  real_yoy  YoY % change of series[0] / series[1]  (deflated level)
  ann3/ann6 3- / 6-month annualized % change (monthly series only)
  ma4       4-period moving average (level)
  ma3_yoy   3-period moving average of YoY   ("3/12")
  ma12_yoy  12-period moving average of YoY  ("12/12")
  avg_yoy   mean of the YoY of every series listed (GDP/GDI average)
"""

# freq: D daily, W weekly, M monthly, Q quarterly
# syn: (kind, base, vol)  kind 'log' = trending level, 'rate' = mean-reverting
SERIES = {
    # Lens 1
    "M2SL":               {"freq": "M", "syn": ("log", 4000, 0.004)},
    "PCEPILFE":           {"freq": "M", "syn": ("log", 60, 0.002)},
    "M2V":                {"freq": "Q", "syn": ("rate", 1.4, 0.02)},
    "T10Y2Y":             {"freq": "D", "syn": ("rate", 0.5, 0.03)},
    "T10Y3M":             {"freq": "D", "syn": ("rate", 1.0, 0.04)},
    "DFII10":             {"freq": "D", "syn": ("rate", 1.2, 0.04)},
    "NFCI":               {"freq": "W", "syn": ("rate", -0.3, 0.05)},
    # Lens 2
    "BAMLH0A0HYM2":       {"freq": "D", "syn": ("rate", 4.5, 0.08)},
    "BAMLC0A4CBBB":       {"freq": "D", "syn": ("rate", 1.8, 0.03)},
    "DRTSCILM":           {"freq": "Q", "syn": ("rate", 5.0, 6.0)},
    "BUSLOANS":           {"freq": "M", "syn": ("log", 1500, 0.004)},
    "DRBLACBS":           {"freq": "Q", "syn": ("rate", 1.2, 0.08)},
    "DRCCLACBS":          {"freq": "Q", "syn": ("rate", 3.0, 0.15)},
    # Lens 3
    "CUSR0000SASL2RS":    {"freq": "M", "syn": ("log", 250, 0.003)},
    "CUSR0000SACL1E":     {"freq": "M", "syn": ("log", 150, 0.001)},
    "T5YIFR":             {"freq": "D", "syn": ("rate", 2.2, 0.02)},
    # Lens 4
    "GDPC1":              {"freq": "Q", "syn": ("log", 20000, 0.007)},
    "A261RX1Q020SBEA":    {"freq": "Q", "syn": ("log", 20000, 0.008)},
    "INDPRO":             {"freq": "M", "syn": ("log", 100, 0.006)},
    "RRSFS":              {"freq": "M", "syn": ("log", 600000, 0.006)},
    "NEWORDER":           {"freq": "M", "syn": ("log", 70000, 0.012)},
    "ICSA":               {"freq": "W", "syn": ("rate", 230000, 8000)},
    "TEMPHELPS":          {"freq": "M", "syn": ("log", 3000, 0.006)},
    "SAHMREALTIME":       {"freq": "M", "syn": ("rate", 0.2, 0.08)},
    # Recession shading
    "USREC":              {"freq": "M", "syn": ("rec", 0, 0)},
}

LENSES = [
    {"id": "liquidity", "name": "Liquidity & Financial Conditions", "tag": "Leads 6-12 months"},
    {"id": "credit",    "name": "Credit Stress & Lending",          "tag": "Transmission"},
    {"id": "inflation", "name": "Inflation Under the Hood",         "tag": "Stickiness vs. noise"},
    {"id": "output",    "name": "Output, Labor & Momentum",         "tag": "Rate of change"},
]


def T(label, series, tf="level", axis="y", headline=False, dash=None):
    return {"label": label, "series": series if isinstance(series, list) else [series],
            "tf": tf, "axis": axis, "headline": headline, "dash": dash}


PANELS = [
    # ---------------- Lens 1 ----------------
    {"id": "real_m2", "lens": "liquidity", "title": "Real M2 growth & velocity",
     "units": "% YoY", "units2": "M2 velocity", "hlines": [0],
     "note": "M2SL deflated by core PCE, vs M2V on the right axis. Nominal money growth misleads in inflationary regimes.",
     "traces": [T("Real M2 YoY", ["M2SL", "PCEPILFE"], "real_yoy", headline=True),
                T("M2 velocity (rhs)", "M2V", "level", axis="y2", dash="dot")]},
    {"id": "curve", "lens": "liquidity", "title": "Yield curve & real rates",
     "units": "%", "hlines": [0],
     "note": "Re-steepening after an inversion tends to be more actionable than the inversion itself.",
     "traces": [T("10Y-2Y", "T10Y2Y", headline=True), T("10Y-3M", "T10Y3M"),
                T("10Y TIPS real yield", "DFII10", dash="dot")]},
    {"id": "nfci", "lens": "liquidity", "title": "Chicago Fed NFCI",
     "units": "index", "hlines": [0],
     "note": "Weekly composite of 105 money market, debt and equity indicators. Below zero = looser than average.",
     "traces": [T("NFCI", "NFCI", headline=True)]},
    # ---------------- Lens 2 ----------------
    {"id": "spreads", "lens": "credit", "title": "High-yield & BBB OAS",
     "units": "% pts",
     "note": "Credit usually prices default risk before equities or GDP revisions react.",
     "traces": [T("High yield OAS", "BAMLH0A0HYM2", headline=True), T("BBB OAS", "BAMLC0A4CBBB")]},
    {"id": "lending", "lens": "credit", "title": "C&I lending standards vs loan growth",
     "units": "Net % tightening", "units2": "% YoY", "hlines": [0],
     "note": "SLOOS net tightening of C&I standards (lhs) leads earnings and capex slowdowns by 2-3 quarters.",
     "traces": [T("Net % tightening C&I (SLOOS)", "DRTSCILM", headline=True),
                T("C&I loans YoY (rhs)", "BUSLOANS", "yoy", axis="y2", dash="dot")]},
    {"id": "delinq", "lens": "credit", "title": "Delinquency rates",
     "units": "%",
     "note": "Is stress isolated to consumers or spilling into commercial balance sheets?",
     "traces": [T("Business loans", "DRBLACBS", headline=True), T("Credit cards", "DRCCLACBS")]},
    # ---------------- Lens 3 ----------------
    {"id": "core_pce", "lens": "inflation", "title": "Core PCE: 3m & 6m annualized vs YoY",
     "units": "%", "hlines": [2],
     "note": "YoY lags on base effects; short annualized paces show turning points sooner.",
     "traces": [T("3m annualized", "PCEPILFE", "ann3", headline=True),
                T("6m annualized", "PCEPILFE", "ann6"), T("YoY", "PCEPILFE", "yoy", dash="dot")]},
    {"id": "supercore", "lens": "inflation", "title": "Services ex-shelter vs core goods (CPI, 3m ann.)",
     "units": "%", "hlines": [0],
     "note": "Proxy for supercore: CPI services less rent of shelter (wage-driven) against core goods.",
     "traces": [T("Services less rent of shelter", "CUSR0000SASL2RS", "ann3", headline=True),
                T("Core goods", "CUSR0000SACL1E", "ann3")]},
    {"id": "t5yifr", "lens": "inflation", "title": "5Y5Y forward inflation expectation",
     "units": "%", "hlines": [2],
     "note": "Are long-run expectations anchored despite short-term oil or food spikes?",
     "traces": [T("5Y5Y forward", "T5YIFR", headline=True)]},
    # ---------------- Lens 4 ----------------
    {"id": "gdp_gdi", "lens": "output", "title": "Real GDP vs GDI",
     "units": "% YoY", "hlines": [0],
     "note": "When GDP and GDI diverge, their average is a cleaner read before benchmark revisions.",
     "traces": [T("GDP", "GDPC1", "yoy"), T("GDI", "A261RX1Q020SBEA", "yoy", dash="dot"),
                T("Average", ["GDPC1", "A261RX1Q020SBEA"], "avg_yoy", headline=True)]},
    {"id": "indpro", "lens": "output", "title": "Industrial production: 3/12 vs 12/12",
     "units": "% YoY (MA)", "hlines": [0], "momentum": True,
     "note": "3-mo MA of YoY above the 12-mo MA = accelerating; below = slowing.",
     "traces": [T("3/12", "INDPRO", "ma3_yoy", headline=True), T("12/12", "INDPRO", "ma12_yoy", dash="dot")]},
    {"id": "retail", "lens": "output", "title": "Real retail sales: 3/12 vs 12/12",
     "units": "% YoY (MA)", "hlines": [0], "momentum": True,
     "note": "Same momentum check on real consumer spending.",
     "traces": [T("3/12", "RRSFS", "ma3_yoy", headline=True), T("12/12", "RRSFS", "ma12_yoy", dash="dot")]},
    {"id": "capgoods", "lens": "output", "title": "Core capex orders: 3/12 vs 12/12",
     "units": "% YoY (MA)", "hlines": [0], "momentum": True,
     "note": "Nondefense capital goods ex-aircraft new orders.",
     "traces": [T("3/12", "NEWORDER", "ma3_yoy", headline=True), T("12/12", "NEWORDER", "ma12_yoy", dash="dot")]},
    {"id": "claims", "lens": "output", "title": "Jobless claims & temp help",
     "units": "Initial claims, 4wk avg", "units2": "Temp help % YoY", "hlines2": [0],
     "note": "Temp staffing almost always rolls over before full-time payrolls.",
     "traces": [T("Initial claims 4wk MA", "ICSA", "ma4", headline=True),
                T("Temp help YoY (rhs)", "TEMPHELPS", "yoy", axis="y2", dash="dot")]},
    {"id": "sahm", "lens": "output", "title": "Sahm Rule indicator",
     "units": "pp", "hlines": [0.5],
     "note": "Reading at or above 0.5 has historically signalled a recession start.",
     "traces": [T("Sahm Rule (real time)", "SAHMREALTIME", headline=True)]},
]
