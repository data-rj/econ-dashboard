import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import yfinance as yf
from fredapi import Fred
from datetime import datetime
import os

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Economic Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ──────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600&display=swap');

  html, body, [class*="css"] {
      font-family: 'IBM Plex Sans', sans-serif;
      background-color: #ffffff;
      color: #2b2f36;
  }

  /* Sidebar */
  section[data-testid="stSidebar"] {
      background-color: #f5f7fa;
      border-right: 1px solid #dde2e8;
  }
  section[data-testid="stSidebar"] .stRadio label {
      font-family: 'IBM Plex Mono', monospace;
      font-size: 0.82rem;
      color: #5b6470;
      padding: 4px 0;
  }
  section[data-testid="stSidebar"] .stRadio label:hover {
      color: #14375e;
  }

  /* Main header */
  .dash-header {
      font-family: 'IBM Plex Mono', monospace;
      font-size: 0.72rem;
      letter-spacing: 0.18em;
      text-transform: uppercase;
      color: #14375e;
      margin-bottom: 2px;
  }
  .dash-title {
      font-family: 'IBM Plex Sans', sans-serif;
      font-size: 1.9rem;
      font-weight: 600;
      color: #14213d;
      margin-bottom: 0;
      line-height: 1.1;
  }
  .dash-subtitle {
      font-family: 'IBM Plex Mono', monospace;
      font-size: 0.75rem;
      color: #7a8290;
      margin-top: 4px;
      margin-bottom: 24px;
  }

  /* Section headers */
  .section-header {
      font-family: 'IBM Plex Mono', monospace;
      font-size: 0.68rem;
      letter-spacing: 0.2em;
      text-transform: uppercase;
      color: #14375e;
      border-bottom: 1px solid #dde2e8;
      padding-bottom: 6px;
      margin-top: 32px;
      margin-bottom: 20px;
  }

  /* Metric cards */
  .metric-row {
      display: flex;
      gap: 12px;
      margin-bottom: 24px;
      flex-wrap: wrap;
  }
  .metric-card {
      background: #f5f7fa;
      border: 1px solid #dde2e8;
      border-radius: 6px;
      padding: 14px 18px;
      min-width: 160px;
      flex: 1;
  }
  .metric-label {
      font-family: 'IBM Plex Mono', monospace;
      font-size: 0.65rem;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: #7a8290;
      margin-bottom: 4px;
  }
  .metric-value {
      font-family: 'IBM Plex Mono', monospace;
      font-size: 1.4rem;
      font-weight: 600;
      color: #14213d;
  }
  .metric-sub {
      font-family: 'IBM Plex Mono', monospace;
      font-size: 0.68rem;
      color: #5b6470;
      margin-top: 2px;
  }
  .metric-pos { color: #1e7d32; }
  .metric-neg { color: #b91c1c; }
  .metric-neu { color: #b8860b; }

  /* Chart container */
  .chart-wrap {
      background: #f5f7fa;
      border: 1px solid #dde2e8;
      border-radius: 6px;
      padding: 4px;
      margin-bottom: 16px;
  }

  /* Spinner / status */
  .stSpinner > div { border-top-color: #14375e !important; }

  /* Divider */
  hr { border-color: #dde2e8; }

  /* Streamlit default overrides */
  .block-container { padding-top: 2rem; padding-bottom: 2rem; }
  h1, h2, h3 { color: #14213d; }
</style>
""", unsafe_allow_html=True)

# ── Chart styling defaults ──────────────────────────────────────────────────────
CHART_BG    = "#f5f7fa"
AXIS_COLOR  = "#7a8290"
TEXT_COLOR  = "#5b6470"
GRID_COLOR  = "#dde2e8"
REC_COLOR   = "#a9b4c0"

def style_ax(ax, fig):
    fig.patch.set_facecolor(CHART_BG)
    ax.set_facecolor(CHART_BG)
    ax.tick_params(colors=TEXT_COLOR, labelsize=8)
    ax.xaxis.label.set_color(TEXT_COLOR)
    ax.yaxis.label.set_color(TEXT_COLOR)
    for spine in ax.spines.values():
        spine.set_edgecolor(AXIS_COLOR)
    ax.title.set_color("#2b2f36")
    ax.title.set_fontsize(10)
    if hasattr(ax, 'suptitle'):
        fig.suptitle(ax.get_title(), color="#14213d")
    ax.grid(True, color=GRID_COLOR, linewidth=0.5, linestyle='--', alpha=0.5)
    ax.set_axisbelow(True)

def style_fig(fig, axes_list):
    fig.patch.set_facecolor(CHART_BG)
    for ax in axes_list:
        ax.set_facecolor(CHART_BG)
        ax.tick_params(colors=TEXT_COLOR, labelsize=8)
        for spine in ax.spines.values():
            spine.set_edgecolor(AXIS_COLOR)
        ax.xaxis.label.set_color(TEXT_COLOR)
        ax.yaxis.label.set_color(TEXT_COLOR)
        ax.grid(True, color=GRID_COLOR, linewidth=0.5, linestyle='--', alpha=0.5)
        ax.set_axisbelow(True)
    # Style suptitle if present
    if fig._suptitle:
        fig._suptitle.set_color("#14213d")
        fig._suptitle.set_fontsize(12)
        fig._suptitle.set_fontweight('semibold')

def legend_style(ax):
    leg = ax.get_legend()
    if leg is None:
        leg = ax.legend(loc="best", fontsize=8, frameon=True)
    if leg:
        leg.get_frame().set_facecolor("#ffffff")
        leg.get_frame().set_edgecolor(AXIS_COLOR)
        for text in leg.get_texts():
            text.set_color(TEXT_COLOR)
            text.set_fontsize(8)

def years_control(label, default, key):
    col, _ = st.columns([1, 5])
    with col:
        return st.number_input(label, min_value=1, max_value=50,
                                value=default, step=1, key=key)

# ── FRED + data loading ─────────────────────────────────────────────────────────
@st.cache_resource
def get_fred():
    api_key = st.secrets.get("FRED_API_KEY", os.environ.get("FRED_API_KEY", ""))
    if not api_key:
        st.error("⚠️  FRED API key not found. Add it to `.streamlit/secrets.toml` as `FRED_API_KEY = 'your_key'`")
        st.stop()
    return Fred(api_key=api_key)

@st.cache_data(ttl=3600)
def load_fred_series():
    fred = get_fred()
    data = {}
    series_map = {
        "gdp":              "GDPC1",
        "cpi":              "CPIAUCSL",
        "unrate":           "UNRATE",
        "real_pce":         "PCEC96",
        "real_pi":          "W875RX1",
        "employ":           "PAYEMS",
        "employ_diffusion": "SMS00000000000000023",
        "savings_rate":     "PSAVERT",
        "real_priv_inv":    "GPDIC1",
        "real_gov_inv":     "GCEC1",
        "real_netexp":      "NETEXC",
        "pce_index":        "PCEPI",
        "core_pce_index":   "PCEPILFE",
        "cpi_nsa":          "CPIAUCNS",
        "core_cpi_nsa":     "CPILFENS",
        "core_cpi":         "CPILFESL",
        "indpro":           "INDPRO",
        "initial_claims":   "IC4WSA",
        "m2":               "M2SL",
        "productivity":     "OPHNFB",
        "employ_level":     "CE16OV",
        "ppi":              "PPIFIS",
        "ppi_core":         "PPIFES",
        "delinq":           "DRBLACBS",
        "chargeoff":        "CORBLACBS",
        "dgorder":          "DGORDER",
        "neworder":         "NEWORDER",
        "anxavs":           "ANXAVS",
        "amtmuo":           "AMTMUO",
        "pcuomfgomfg":      "PCUOMFGOMFG",
        "mnfctrisa":        "MNFCTRISA",
        "amtmfi":           "AMTMFI",
        "amtmwi":           "AMTMWI",
        "ten_three_spread": "T10Y3M",
        "ten_two_spread":   "T10Y2Y",
        "usrec":            "USREC",
        "trim_pce":         "PCETRIM12M159SFRBDAL",
        "trim_cpi":         "TRMMEANCPIM159SFRBCLE",
    }
    for key, series_id in series_map.items():
        try:
            data[key] = fred.get_series(series_id)
        except Exception as e:
            st.warning(f"Could not load {series_id}: {e}")
            data[key] = pd.Series(dtype=float)
    return data

@st.cache_data(ttl=3600)
def load_equities():
    sp500   = yf.download('^SPX',  start='1990-01-01', interval='1wk', auto_adjust=True, progress=False)
    sp500ew = yf.download('RSP',   start='2003-05-01', interval='1wk', auto_adjust=True, progress=False)
    return sp500, sp500ew

# ── S&P 500 constituents + fundamentals ─────────────────────────────────────────
_REVENUE_ROWS  = ["Total Revenue", "TotalRevenue", "Operating Revenue"]
_EARNINGS_ROWS = ["Net Income", "NetIncome", "Net Income Common Stockholders",
                   "Net Income Continuous Operations"]
_EBITDA_ROWS   = ["EBITDA", "Normalized EBITDA"]

@st.cache_data(ttl=86400, show_spinner="Loading S&P 500 constituent list...")
def load_sp500_constituents():
    """Symbol / Security / GICS Sector for the current S&P 500. Tries a live
    pull from Wikipedia first; falls back to the bundled seed list in data/
    (a partial, large-cap sample) if that fails, e.g. no network access."""
    try:
        tables = pd.read_html("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies")
        df = tables[0][["Symbol", "Security", "GICS Sector"]].copy()
        df["Symbol"] = df["Symbol"].str.replace(".", "-", regex=False)
        return df.reset_index(drop=True)
    except Exception:
        df = load_local_file("sp500_constituents.csv", "csv")
        return df if df is not None else pd.DataFrame(columns=["Symbol", "Security", "GICS Sector"])

def _pick_row(df, candidates):
    for name in candidates:
        if name in df.index:
            return df.loc[name]
    return None

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_company_financials(ticker):
    """Annual revenue, EBITDA & net income history for one ticker, oldest -> newest.
    EBITDA is optional (many financials/REITs don't report it) and comes back as
    NaN when missing. Returns None if the ticker has no usable Revenue/Earnings data."""
    try:
        stmt = yf.Ticker(ticker).income_stmt
        if stmt is None or stmt.empty:
            return None
        stmt = stmt[sorted(stmt.columns)]
        revenue  = _pick_row(stmt, _REVENUE_ROWS)
        earnings = _pick_row(stmt, _EARNINGS_ROWS)
        ebitda   = _pick_row(stmt, _EBITDA_ROWS)
        if revenue is None or earnings is None:
            return None
        data = {"Revenue": revenue, "Earnings": earnings}
        data["EBITDA"] = ebitda if ebitda is not None else np.nan
        out = pd.DataFrame(data).dropna(subset=["Revenue", "Earnings"], how="all")
        return out if len(out) >= 2 else None
    except Exception:
        return None

def growth_metrics(fin_df):
    """Latest YoY growth % and multi-year CAGR % for revenue & earnings."""
    years = len(fin_df) - 1
    rev, earn = fin_df["Revenue"], fin_df["Earnings"]
    return {
        "rev_yoy":   (rev.iloc[-1] / rev.iloc[-2] - 1) * 100 if rev.iloc[-2] else np.nan,
        "earn_yoy":  (earn.iloc[-1] / earn.iloc[-2] - 1) * 100 if earn.iloc[-2] else np.nan,
        "rev_cagr":  ((rev.iloc[-1] / rev.iloc[0]) ** (1 / years) - 1) * 100 if years > 0 and rev.iloc[0] > 0 else np.nan,
        "earn_cagr": ((earn.iloc[-1] / earn.iloc[0]) ** (1 / years) - 1) * 100 if years > 0 and earn.iloc[0] > 0 else np.nan,
        "years":     years,
    }

_AGG_METRICS = ["Revenue", "EBITDA", "Earnings"]

@st.cache_data(ttl=86400, show_spinner="Aggregating S&P 500 financial trends...")
def aggregate_sp500_trend(tickers_df, sample_n, seed=42):
    """Index-level annual YoY growth trend for Revenue, EBITDA & Net Income.

    Rather than averaging individual companies' growth rates, this sums each
    metric across a live sample of constituents for every fiscal year, then
    takes YoY growth of those sums -- a value-weighted proxy for aggregate
    corporate America growth. Each year-over-year step only counts companies
    that reported in both years, so entrants/exits from the sample don't
    distort the trend. Sampling (rather than all ~500 names) keeps this
    responsive and avoids Yahoo Finance rate limits. Fiscal years are bucketed
    by the calendar year of the period-end date, so off-calendar fiscal years
    (e.g. Sep/Jun year-ends) are an approximation.
    """
    sample = tickers_df.sample(n=min(sample_n, len(tickers_df)), random_state=seed)
    long_rows, failed = [], 0
    for _, row in sample.iterrows():
        fin = fetch_company_financials(row["Symbol"])
        if fin is None:
            failed += 1
            continue
        for dt, vals in fin.iterrows():
            long_rows.append({
                "Ticker": row["Symbol"], "FY": dt.year,
                "Revenue": vals.get("Revenue"), "EBITDA": vals.get("EBITDA"),
                "Earnings": vals.get("Earnings"),
            })
    long_df = pd.DataFrame(long_rows)
    if long_df.empty:
        return pd.DataFrame(), failed, len(sample)

    years = sorted(long_df["FY"].unique())
    records = []
    for metric in _AGG_METRICS:
        wide = long_df.pivot_table(index="Ticker", columns="FY", values=metric)
        for y0, y1 in zip(years[:-1], years[1:]):
            if y0 not in wide.columns or y1 not in wide.columns:
                continue
            paired = wide[[y0, y1]].dropna()
            if paired.empty or paired[y0].sum() == 0:
                continue
            growth = (paired[y1].sum() / paired[y0].sum() - 1) * 100
            records.append({"Metric": metric, "FiscalYear": y1, "YoY Growth": growth, "N": len(paired)})
    return pd.DataFrame(records), failed, len(sample)

def _fmt_pct(v):
    return "N/A" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:+.1f}%"

def _pct_class(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return ""
    return "metric-pos" if v > 0 else "metric-neg"

def load_local_file(filename, file_type="excel"):
    base = os.path.dirname(__file__)
    path = os.path.join(base, "data", filename)
    if not os.path.exists(path):
        return None
    try:
        if file_type == "excel":
            return pd.read_excel(path)
        else:
            return pd.read_csv(path)
    except Exception as e:
        st.warning(f"Could not load {filename}: {e}")
        return None

# ── Recession shading helper ────────────────────────────────────────────────────
def plot_recessions(ax, recession_data, start_date):
    rec = recession_data[recession_data.index >= start_date]
    if rec.empty:
        return
    in_rec = False
    rec_start = None
    periods = []
    if rec.iloc[0] == 1:
        rec_start = rec.index[0]
        in_rec = True
    for i in range(1, len(rec)):
        val = rec.iloc[i]
        dt  = rec.index[i]
        if not in_rec and val == 1:
            rec_start = dt
            in_rec = True
        elif in_rec and val == 0:
            periods.append((rec_start, dt))
            in_rec = False
    if in_rec and rec_start is not None:
        periods.append((rec_start, rec.index[-1]))
    for start, end in periods:
        ax.axvspan(start, end, color=REC_COLOR, alpha=0.35)

# ── Sidebar navigation ──────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='font-family: IBM Plex Mono, monospace; font-size: 0.65rem;
                letter-spacing: 0.2em; text-transform: uppercase;
                color: #14375e; margin-bottom: 4px;'>Dashboard</div>
    <div style='font-family: IBM Plex Sans, sans-serif; font-size: 1.1rem;
                font-weight: 600; color: #14213d; margin-bottom: 2px;'>US Economy</div>
    <div style='font-family: IBM Plex Mono, monospace; font-size: 0.68rem;
                color: #7a8290; margin-bottom: 24px;'>Live FRED Data</div>
    """, unsafe_allow_html=True)

    section = st.radio(
        "Navigate",
        ["🏛  US Economy", "👤  The Consumer", "🏢  Corporate America",
         "📈  S&P 500 Growth", "📐  Other Indicators"],
        label_visibility="collapsed"
    )

    st.markdown("---")
    st.markdown("""
    <div style='font-family: IBM Plex Mono, monospace; font-size: 0.62rem;
                color: #7a8290; line-height: 1.6;'>
    Data: FRED · Yahoo Finance<br>
    Refresh: hourly cache<br>
    Recessions: NBER (shaded)
    </div>
    """, unsafe_allow_html=True)

    if st.button("🔄  Refresh Data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ── Load data ───────────────────────────────────────────────────────────────────
with st.spinner("Loading economic data from FRED..."):
    D = load_fred_series()

usrec = D["usrec"]

# ── Header ──────────────────────────────────────────────────────────────────────
now_str = datetime.now().strftime("%B %d, %Y  %H:%M")
st.markdown(f"""
<div class='dash-header'>Economic Intelligence Dashboard</div>
<div class='dash-title'>{section.split("  ")[1]}</div>
<div class='dash-subtitle'>Updated {now_str} · Data via FRED API · Shaded regions = NBER recessions</div>
""", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════════
# SECTION 1 — US ECONOMY
# ════════════════════════════════════════════════════════════════════════════════
if section == "🏛  US Economy":

    # ── Derived series ──
    gdp          = D["gdp"]
    gdp_cagr     = (((gdp.pct_change(1) + 1) ** 4) - 1) * 100
    gdp_yoy      = gdp.pct_change(4) * 100
    gdp_ttm      = gdp.rolling(4).sum()
    gdp_ttm_yoy  = gdp_ttm.pct_change(4) * 100

    cpi          = D["cpi"]
    core_cpi     = D["core_cpi"]
    pce_index    = D["pce_index"]
    core_pce_idx = D["core_pce_index"]
    cpi_yoy      = cpi.pct_change(12, fill_method=None) * 100
    core_cpi_yoy = core_cpi.pct_change(12, fill_method=None) * 100
    pce_yoy      = pce_index.pct_change(12) * 100
    core_pce_yoy = core_pce_idx.pct_change(12) * 100
    trim_pce     = D["trim_pce"]
    trim_cpi     = D["trim_cpi"]

    t10t3        = D["ten_three_spread"]
    t10t2        = D["ten_two_spread"]

    employ       = D["employ"]
    employ_chg   = employ.diff(1)

    # ── KPI cards ──
    latest_gdp_val  = gdp_cagr.dropna().iloc[-1]
    latest_cpi_val  = cpi_yoy.dropna().iloc[-1]
    latest_t10t3    = t10t3.dropna().iloc[-1]
    latest_emp_chg  = employ_chg.dropna().iloc[-1]

    def color_class(val, positive_good=True):
        if positive_good:
            return "metric-pos" if val > 0 else "metric-neg"
        else:
            return "metric-neg" if val > 0 else "metric-pos"

    st.markdown(f"""
    <div class='metric-row'>
      <div class='metric-card'>
        <div class='metric-label'>GDP QoQ CAGR</div>
        <div class='metric-value {color_class(latest_gdp_val)}'>{latest_gdp_val:+.1f}%</div>
        <div class='metric-sub'>Latest quarter</div>
      </div>
      <div class='metric-card'>
        <div class='metric-label'>CPI YoY</div>
        <div class='metric-value {color_class(latest_cpi_val, False)}'>{latest_cpi_val:.1f}%</div>
        <div class='metric-sub'>vs 2.0% target</div>
      </div>
      <div class='metric-card'>
        <div class='metric-label'>10Y–3M Spread</div>
        <div class='metric-value {color_class(latest_t10t3)}'>{latest_t10t3:+.2f}%</div>
        <div class='metric-sub'>Yield curve</div>
      </div>
      <div class='metric-card'>
        <div class='metric-label'>Nonfarm Payrolls</div>
        <div class='metric-value {color_class(latest_emp_chg)}'>{latest_emp_chg:+,.0f}</div>
        <div class='metric-sub'>Monthly change (000s)</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── GDP Charts ──
    st.markdown("<div class='section-header'>GDP Growth</div>", unsafe_allow_html=True)
    col1, col2 = st.columns(2)

    with col1:
        latest_gdp_date = gdp.index.max()
        yrs_gdp_short = years_control("Year", 3, "yrs_gdp_short")
        start = latest_gdp_date - pd.DateOffset(years=yrs_gdp_short)
        df_f = pd.DataFrame({"QoQ CAGR": gdp_cagr, "YoY Growth": gdp_yoy}).dropna()
        df_f = df_f[df_f.index >= start]

        fig, ax = plt.subplots(figsize=(7, 4))
        ax.bar(df_f.index, df_f["QoQ CAGR"], color="#1a3a6b", width=60,
               label=f"QoQ CAGR: Q{df_f.index.max().quarter} @ {df_f['QoQ CAGR'].iloc[-1]:.1f}%")
        ax.plot(df_f.index, df_f["YoY Growth"], color="#b91c1c", lw=2,
                label=f"YoY Growth: Q{df_f.index.max().quarter} @ {df_f['YoY Growth'].iloc[-1]:.1f}%")
        plot_recessions(ax, usrec, start)
        ax.axhline(0, color=AXIS_COLOR, lw=0.8)
        ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.0f}%'))
        ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
        plt.xticks(rotation=45)
        style_fig(fig, [ax])
        legend_style(ax)
        fig.suptitle(f"GDP Growth Rates — Last {yrs_gdp_short} Years")
        plt.tight_layout()
        st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
        st.pyplot(fig)
        st.markdown("</div>", unsafe_allow_html=True)
        plt.close(fig)

    with col2:
        yrs_gdp_long = years_control("Years", 10, "yrs_gdp_long")
        start = latest_gdp_date - pd.DateOffset(years=yrs_gdp_long)
        df_f2 = pd.DataFrame({"QoQ": gdp.pct_change(1)*100, "YoY": gdp_yoy, "R4Q": gdp_ttm_yoy}).dropna()
        df_f2 = df_f2[df_f2.index >= start]

        fig, ax = plt.subplots(figsize=(7, 4))
        ax.bar(df_f2.index, df_f2["QoQ"], color="#1a3a6b", width=60,
               label=f"QoQ: Q{df_f2.index.max().quarter} @ {df_f2['QoQ'].iloc[-1]:.1f}%")
        ax.plot(df_f2.index, df_f2["YoY"], color="#b91c1c", lw=2,
                label=f"YoY: Q{df_f2.index.max().quarter} @ {df_f2['YoY'].iloc[-1]:.1f}%")
        ax.plot(df_f2.index, df_f2["R4Q"], color="#1e7d32", lw=2,
                label=f"R4Q: Q{df_f2.index.max().quarter} @ {df_f2['R4Q'].iloc[-1]:.1f}%")
        plot_recessions(ax, usrec, start)
        ax.set_ylim(-3, 10)
        ax.axhline(0, color=AXIS_COLOR, lw=0.8)
        ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.0f}%'))
        ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
        plt.xticks(rotation=45)
        style_fig(fig, [ax])
        legend_style(ax)
        fig.suptitle(f"GDP Growth Rates — Last {yrs_gdp_long} Years")
        plt.tight_layout()
        st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
        st.pyplot(fig)
        st.markdown("</div>", unsafe_allow_html=True)
        plt.close(fig)

    # ── S&P 500 ──
    st.markdown("<div class='section-header'>Equity Market</div>", unsafe_allow_html=True)
    with st.spinner("Loading equity data..."):
        sp500, sp500ew = load_equities()

    latest_eq = max(sp500["Close"].index.max(), sp500ew["Close"].index.max())
    yrs_equity = years_control("Years", 1, "yrs_equity")
    start_eq  = latest_eq - pd.DateOffset(years=yrs_equity)
    sp_f   = sp500["Close"][sp500["Close"].index >= start_eq]
    spew_f = sp500ew["Close"][sp500ew["Close"].index >= start_eq]

    def cum_ret(s):
        s = s.iloc[:, 0] if isinstance(s, pd.DataFrame) else s
        init = s.iloc[0]
        return ((s / init) - 1) * 100 if init != 0 else pd.Series(0.0, index=s.index)

    sp_ret   = cum_ret(sp_f);   sp_ret.name   = "SP500"
    spew_ret = cum_ret(spew_f); spew_ret.name = "SP500 EW"
    eq_df = pd.concat([sp_ret, spew_ret], axis=1).dropna()

    col1, col2 = st.columns([2, 1])
    with col1:
        fig, ax = plt.subplots(figsize=(9, 4))
        ax.plot(eq_df.index, eq_df["SP500"],   color="#1a3a6b", lw=2,
                label=f"S&P 500 (cap-wt): {eq_df.index.max().strftime('%b %d')} @ {eq_df['SP500'].iloc[-1]:.1f}%")
        ax.plot(eq_df.index, eq_df["SP500 EW"], color="#b91c1c", lw=2,
                label=f"S&P 500 Equal-Wt: {eq_df.index.max().strftime('%b %d')} @ {eq_df['SP500 EW'].iloc[-1]:.1f}%")
        ax.axhline(0, color=AXIS_COLOR, lw=0.8)
        ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.0f}%'))
        ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
        plt.xticks(rotation=45)
        style_fig(fig, [ax])
        legend_style(ax)
        fig.suptitle(f"S&P 500 vs Equal-Weight — Cumulative Return ({yrs_equity} Year)")
        plt.tight_layout()
        st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
        st.pyplot(fig)
        st.markdown("</div>", unsafe_allow_html=True)
        plt.close(fig)

    # ── Treasury Spreads ──
    st.markdown("<div class='section-header'>Treasury Spreads</div>", unsafe_allow_html=True)
    t_df = pd.DataFrame({"10Y-3M": t10t3, "10Y-2Y": t10t2}).resample("W").last().dropna()
    yrs_treasury = years_control("Years", 5,"yrs_treasury")
    start_t = t_df.index.max() - pd.DateOffset(years=yrs_treasury)
    t_f = t_df[t_df.index >= start_t]

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(t_f.index, t_f["10Y-3M"], color="#1a3a6b", lw=2,
            label=f"10Y–3M: {t_f.index.max().strftime('%b %d')} @ {t_f['10Y-3M'].iloc[-1]:+.2f}%")
    ax.plot(t_f.index, t_f["10Y-2Y"], color="#b91c1c", lw=2,
            label=f"10Y–2Y: {t_f.index.max().strftime('%b %d')} @ {t_f['10Y-2Y'].iloc[-1]:+.2f}%")
    ax.fill_between(t_f.index, t_f["10Y-3M"], 0,
                    where=(t_f["10Y-3M"] < 0), color="#b91c1c", alpha=0.12, label="Inversion")
    plot_recessions(ax, usrec, start_t)
    ax.axhline(0, color=AXIS_COLOR, lw=1.2)
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.1f}%'))
    ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
    plt.xticks(rotation=45)
    style_fig(fig, [ax])
    legend_style(ax)
    fig.suptitle(f"Treasury Yield Curve Spreads — Last {yrs_treasury} Years (Weekly)")
    plt.tight_layout()
    st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
    st.pyplot(fig)
    st.markdown("</div>", unsafe_allow_html=True)
    plt.close(fig)

    # ── Inflation ──
    st.markdown("<div class='section-header'>Inflation</div>", unsafe_allow_html=True)
    col1, col2 = st.columns(2)

    with col1:
        inf_df = pd.DataFrame({"CPI YoY": cpi_yoy, "Core CPI YoY": core_cpi_yoy}).dropna()
        yrs_cpi_macro = years_control("Years", 10, "yrs_cpi_macro")
        start_i = inf_df.index.max() - pd.DateOffset(years=yrs_cpi_macro)
        inf_f = inf_df[inf_df.index >= start_i]
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot(inf_f.index, inf_f["CPI YoY"],      color="#1a3a6b", lw=2,
                label=f"CPI: {inf_f.index.max().strftime('%b')} @ {inf_f['CPI YoY'].iloc[-1]:.1f}%")
        ax.plot(inf_f.index, inf_f["Core CPI YoY"], color="#b91c1c", lw=2,
                label=f"Core CPI: {inf_f.index.max().strftime('%b')} @ {inf_f['Core CPI YoY'].iloc[-1]:.1f}%")
        ax.axhline(2, color="#b8860b", lw=1, linestyle="--", alpha=0.7, label="2% Target")
        plot_recessions(ax, usrec, start_i)
        ax.axhline(0, color=AXIS_COLOR, lw=0.8)
        ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.0f}%'))
        ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
        plt.xticks(rotation=45)
        style_fig(fig, [ax])
        legend_style(ax)
        fig.suptitle(f"CPI & Core CPI — YoY ({yrs_cpi_macro} Years)")
        plt.tight_layout()
        st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
        st.pyplot(fig)
        st.markdown("</div>", unsafe_allow_html=True)
        plt.close(fig)

    with col2:
        trim_df = pd.DataFrame({
            "Core CPI":    core_cpi_yoy,
            "Core PCE":    core_pce_yoy,
            "Trimmed CPI": trim_cpi,
            "Trimmed PCE": trim_pce,
        }).dropna(how="all")

        yrs_trim = years_control("Years", 20, "yrs_trim")
        start_t2 = trim_df.index.max() - pd.DateOffset(years=yrs_trim)
        trim_f = trim_df[trim_df.index >= start_t2]

        def series_label(name):
            s = trim_f[name].dropna()
            return f"{name}: {s.index[-1].strftime('%b')} @ {s.iloc[-1]:.1f}%"

        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot(trim_f.index, trim_f["Core CPI"],    color="#1a3a6b", lw=2,
            label=series_label("Core CPI"))
        ax.plot(trim_f.index, trim_f["Core PCE"],    color="#b91c1c", lw=2,
            label=series_label("Core PCE"))
        ax.plot(trim_f.index, trim_f["Trimmed CPI"], color="#6a8caf", lw=1.5, linestyle="--",
            label=series_label("Trimmed CPI"))
        ax.plot(trim_f.index, trim_f["Trimmed PCE"], color="#c2621f", lw=1.5, linestyle="--",
            label=series_label("Trimmed PCE"))
        ax.axhline(2, color="#b8860b", lw=1, linestyle="--", alpha=0.7, label="2% Target")
        plot_recessions(ax, usrec, start_t2)
        ax.axhline(0, color=AXIS_COLOR, lw=0.8)
        ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.0f}%'))
        ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
        plt.xticks(rotation=45)
        style_fig(fig, [ax])
        legend_style(ax)
        fig.suptitle(f"Core & Trimmed Inflation — YoY ({yrs_trim} Years)")
        plt.tight_layout()
        st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
        st.pyplot(fig)
        st.markdown("</div>", unsafe_allow_html=True)
        plt.close(fig)

# ════════════════════════════════════════════════════════════════════════════════
# SECTION 2 — THE CONSUMER
# ════════════════════════════════════════════════════════════════════════════════
elif section == "👤  The Consumer":

    real_pce  = D["real_pce"]
    real_pi   = D["real_pi"]
    savings_rate = D["savings_rate"]
    pce_index = D["pce_index"]
    core_pce  = D["core_pce_index"]
    cpi       = D["cpi"]
    core_cpi  = D["core_cpi"]
    ic        = D["initial_claims"]

    real_pce_yoy = real_pce.pct_change(12) * 100
    real_pi_yoy  = real_pi.pct_change(12)  * 100
    pce_yoy      = pce_index.pct_change(12) * 100
    core_pce_yoy = core_pce.pct_change(12)  * 100
    cpi_yoy      = cpi.pct_change(12, fill_method=None) * 100
    core_cpi_yoy = core_cpi.pct_change(12, fill_method=None) * 100
    ic_3mma      = ic.rolling(13).mean()

    # KPI cards
    latest_pce_val = real_pce_yoy.dropna().iloc[-1]
    latest_pi_val  = real_pi_yoy.dropna().iloc[-1]
    latest_cpi_val = cpi_yoy.dropna().iloc[-1]
    latest_ic_val  = ic.dropna().iloc[-1]

    st.markdown(f"""
    <div class='metric-row'>
      <div class='metric-card'>
        <div class='metric-label'>Real PCE YoY</div>
        <div class='metric-value {"metric-pos" if latest_pce_val > 0 else "metric-neg"}'>{latest_pce_val:+.1f}%</div>
        <div class='metric-sub'>Consumer spending</div>
      </div>
      <div class='metric-card'>
        <div class='metric-label'>Real Income YoY</div>
        <div class='metric-value {"metric-pos" if latest_pi_val > 0 else "metric-neg"}'>{latest_pi_val:+.1f}%</div>
        <div class='metric-sub'>Excl. transfers</div>
      </div>
      <div class='metric-card'>
        <div class='metric-label'>CPI YoY</div>
        <div class='metric-value {"metric-neg" if latest_cpi_val > 3 else "metric-neu" if latest_cpi_val > 2 else "metric-pos"}'>{latest_cpi_val:.1f}%</div>
        <div class='metric-sub'>Consumer inflation</div>
      </div>
      <div class='metric-card'>
        <div class='metric-label'>Initial Claims 4wk</div>
        <div class='metric-value {"metric-neg" if latest_ic_val > 300000 else "metric-pos"}'>{latest_ic_val/1000:.0f}K</div>
        <div class='metric-sub'>Unemployment filings</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # Income vs Spending
    st.markdown("<div class='section-header'>Income vs. Spending</div>", unsafe_allow_html=True)
    pce_pi_df = pd.DataFrame({"PCE YoY": real_pce_yoy, "PI YoY": real_pi_yoy, "Savings Rate": savings_rate}).dropna()
    yrs_pce_pi = years_control("Years", 10, "yrs_pce_pi")
    start = pce_pi_df.index.max() - pd.DateOffset(years=yrs_pce_pi)
    pce_pi_f = pce_pi_df[pce_pi_df.index >= start]

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(pce_pi_f.index, pce_pi_f["PCE YoY"], color="#1a3a6b", lw=2,
            label=f"Real Consumption: {pce_pi_f.index.max().strftime('%b')} @ {pce_pi_f['PCE YoY'].iloc[-1]:.1f}%")
    ax.plot(pce_pi_f.index, pce_pi_f["PI YoY"],  color="#b91c1c", lw=2,
            label=f"Real Income (excl transfers): {pce_pi_f.index.max().strftime('%b')} @ {pce_pi_f['PI YoY'].iloc[-1]:.1f}%")
    ax.plot(pce_pi_f.index, pce_pi_f["Savings Rate"], color="#b8860b", lw=2,
            label=f"Personal Savings Rate: {pce_pi_f.index.max().strftime('%b')} @ {pce_pi_f['Savings Rate'].iloc[-1]:.1f}%")
    ax.fill_between(pce_pi_f.index, pce_pi_f["PCE YoY"], pce_pi_f["PI YoY"],
                    where=(pce_pi_f["PCE YoY"] > pce_pi_f["PI YoY"]),
                    color="#b91c1c", alpha=0.08, label="Spending > Income")
    plot_recessions(ax, usrec, start)
    ax.axhline(0, color=AXIS_COLOR, lw=0.8)
    ax.set_ylim(-8, 16)
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.0f}%'))
    ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
    plt.xticks(rotation=45)
    style_fig(fig, [ax])
    legend_style(ax)
    fig.suptitle(f"Real Personal Income vs. Consumption — YoY ({yrs_pce_pi} Years)")
    plt.tight_layout()
    st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
    st.pyplot(fig)
    st.markdown("</div>", unsafe_allow_html=True)
    plt.close(fig)

    # Consumer Inflation
    st.markdown("<div class='section-header'>Consumer Inflation</div>", unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        inf_df = pd.DataFrame({"PCE Deflator YoY": pce_yoy, "Core PCE YoY": core_pce_yoy}).dropna()
        yrs_pce_defl = years_control("Years", 10, "yrs_pce_defl")
        start  = inf_df.index.max() - pd.DateOffset(years=yrs_pce_defl)
        inf_f  = inf_df[inf_df.index >= start]
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot(inf_f.index, inf_f["PCE Deflator YoY"], color="#1a3a6b", lw=2,
                label=f"PCE Deflator: {inf_f.index.max().strftime('%b')} @ {inf_f['PCE Deflator YoY'].iloc[-1]:.1f}%")
        ax.plot(inf_f.index, inf_f["Core PCE YoY"],     color="#b91c1c", lw=2,
                label=f"Core PCE: {inf_f.index.max().strftime('%b')} @ {inf_f['Core PCE YoY'].iloc[-1]:.1f}%")
        ax.axhline(2, color="#b8860b", lw=1, linestyle="--", alpha=0.7, label="2% Target")
        plot_recessions(ax, usrec, start)
        ax.axhline(0, color=AXIS_COLOR, lw=0.8)
        ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.0f}%'))
        ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
        plt.xticks(rotation=45)
        style_fig(fig, [ax])
        legend_style(ax)
        fig.suptitle(f"PCE & Core PCE Deflator — YoY")
        plt.tight_layout()
        st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
        st.pyplot(fig)
        st.markdown("</div>", unsafe_allow_html=True)
        plt.close(fig)

    with col2:
        inf_df2 = pd.DataFrame({"CPI YoY": cpi_yoy, "Core CPI YoY": core_cpi_yoy}).dropna()
        yrs_cpi_consumer = years_control("Years", 10, "yrs_cpi_consumer")
        start   = inf_df2.index.max() - pd.DateOffset(years=yrs_cpi_consumer)
        inf_f2  = inf_df2[inf_df2.index >= start]
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot(inf_f2.index, inf_f2["CPI YoY"],      color="#1a3a6b", lw=2,
                label=f"CPI: {inf_f2.index.max().strftime('%b')} @ {inf_f2['CPI YoY'].iloc[-1]:.1f}%")
        ax.plot(inf_f2.index, inf_f2["Core CPI YoY"], color="#b91c1c", lw=2,
                label=f"Core CPI: {inf_f2.index.max().strftime('%b')} @ {inf_f2['Core CPI YoY'].iloc[-1]:.1f}%")
        ax.axhline(2, color="#b8860b", lw=1, linestyle="--", alpha=0.7, label="2% Target")
        plot_recessions(ax, usrec, start)
        ax.axhline(0, color=AXIS_COLOR, lw=0.8)
        ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.0f}%'))
        ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
        plt.xticks(rotation=45)
        style_fig(fig, [ax])
        legend_style(ax)
        fig.suptitle(f"CPI & Core CPI — YoY")
        plt.tight_layout()
        st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
        st.pyplot(fig)
        st.markdown("</div>", unsafe_allow_html=True)
        plt.close(fig)

    # Consumer Confidence — local file
    st.markdown("<div class='section-header'>Consumer Confidence</div>", unsafe_allow_html=True)
    sentiment_raw = load_local_file("Consumerexpectationscsv.csv", "csv")
    if sentiment_raw is not None:
        hdr = sentiment_raw[sentiment_raw.iloc[:, 0] == "Date"].index[0]
        sent_data = sentiment_raw.iloc[hdr + 1:].copy()
        sent_data.columns = sentiment_raw.iloc[hdr].values
        sent_data = sent_data.rename(columns={"CCS_3": "Value"})
        sent_data["Date"]  = pd.to_datetime(sent_data["Date"], format="%Y-%m") + pd.offsets.MonthEnd(0)
        sent_data["Value"] = pd.to_numeric(sent_data["Value"])
        sentiment = sent_data.set_index("Date")["Value"]
        cci_3mma  = sentiment.rolling(3).mean()
        cci_12mma = sentiment.rolling(12).mean()
        df_cci = pd.DataFrame({"CCI": sentiment, "3MMA": cci_3mma, "12MMA": cci_12mma}).dropna()
        yrs_cci = years_control("Years", 20, "yrs_cci")
        start = df_cci.index.max() - pd.DateOffset(years=yrs_cci)
        df_cci_f = df_cci[df_cci.index >= start]

        fig, ax = plt.subplots(figsize=(12, 4))
        ax.plot(df_cci_f.index, df_cci_f["12MMA"], color="#1a3a6b", lw=2,
                label=f"12MMA: {df_cci_f.index.max().strftime('%b')} @ {df_cci_f['12MMA'].iloc[-1]:.1f}")
        ax.plot(df_cci_f.index, df_cci_f["3MMA"],  color="#b91c1c", lw=2,
                label=f"3MMA: {df_cci_f.index.max().strftime('%b')} @ {df_cci_f['3MMA'].iloc[-1]:.1f}")
        ax.axhline(80, color="#b8860b", lw=1, linestyle="--", alpha=0.8, label="Recession Threshold (80)")
        plot_recessions(ax, usrec, start)
        ax.axhline(0, color=AXIS_COLOR, lw=0.8)
        ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.0f}'))
        ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
        plt.xticks(rotation=45)
        style_fig(fig, [ax])
        legend_style(ax)
        fig.suptitle(f"Consumer Expectations Index — {yrs_cci} Years")
        plt.tight_layout()
        st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
        st.pyplot(fig)
        st.markdown("</div>", unsafe_allow_html=True)
        plt.close(fig)
    else:
        st.info("ℹ️  Consumer confidence data not found. Place `Consumerexpectationscsv.csv` in the `data/` folder.")

    # Initial Claims
    st.markdown("<div class='section-header'>Unemployment Claims</div>", unsafe_allow_html=True)
    df_ic = pd.DataFrame({"Claims": ic, "3Mos MA": ic_3mma}).dropna()
    yrs_claims = years_control("Years", 3, "yrs_claims")
    start = df_ic.index.max() - pd.DateOffset(years=yrs_claims)
    df_ic_f = df_ic[df_ic.index >= start]

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(df_ic_f.index, df_ic_f["Claims"],  color="#1a3a6b", lw=2,
            label=f"4wk Avg: {df_ic_f.index.max().strftime('%b %d')} @ {df_ic_f['Claims'].iloc[-1]/1000:.0f}K")
    ax.plot(df_ic_f.index, df_ic_f["3Mos MA"], color="#b91c1c", lw=2,
            label=f"3-Mo MA: {df_ic_f.index.max().strftime('%b %d')} @ {df_ic_f['3Mos MA'].iloc[-1]/1000:.0f}K")
    ax.set_ylim(150000, None)
    plot_recessions(ax, usrec, start)
    ax.axhline(0, color=AXIS_COLOR, lw=0.8)
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f'{int(x/1000):,}K'))
    ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
    plt.xticks(rotation=45)
    style_fig(fig, [ax])
    legend_style(ax)
    fig.suptitle(f"Initial Unemployment Claims (4wk Avg) — Last {yrs_claims} Years")
    plt.tight_layout()
    st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
    st.pyplot(fig)
    st.markdown("</div>", unsafe_allow_html=True)
    plt.close(fig)

# ════════════════════════════════════════════════════════════════════════════════
# SECTION 3 — CORPORATE AMERICA
# ════════════════════════════════════════════════════════════════════════════════
elif section == "🏢  Corporate America":

    indpro   = D["indpro"]
    dgorder  = D["dgorder"]
    neworder = D["neworder"]
    ppi      = D["ppi"]
    ppi_core = D["ppi_core"]
    delinq   = D["delinq"]
    chargeoff= D["chargeoff"]

    indpro_yoy      = indpro.pct_change(12) * 100
    indpro_3mma_roc = indpro.rolling(3).mean().pct_change(12) * 100
    neworder_3mma_y = neworder.rolling(3).mean().pct_change(12) * 100
    neworder_12mma_y= neworder.rolling(12).mean().pct_change(12) * 100
    ppi_yoy         = ppi.pct_change(12) * 100
    ppi_core_yoy    = ppi_core.pct_change(12) * 100

    latest_ip   = indpro_yoy.dropna().iloc[-1]
    latest_ppi  = ppi_yoy.dropna().iloc[-1]
    latest_del  = delinq.dropna().iloc[-1]
    latest_co   = chargeoff.dropna().iloc[-1]

    st.markdown(f"""
    <div class='metric-row'>
      <div class='metric-card'>
        <div class='metric-label'>Industrial Production YoY</div>
        <div class='metric-value {"metric-pos" if latest_ip > 0 else "metric-neg"}'>{latest_ip:+.1f}%</div>
        <div class='metric-sub'>Manufacturing output</div>
      </div>
      <div class='metric-card'>
        <div class='metric-label'>PPI YoY</div>
        <div class='metric-value {"metric-neg" if latest_ppi > 3 else "metric-pos"}'>{latest_ppi:.1f}%</div>
        <div class='metric-sub'>Producer prices</div>
      </div>
      <div class='metric-card'>
        <div class='metric-label'>Biz Loan Delinquency</div>
        <div class='metric-value {"metric-neg" if latest_del > 2 else "metric-pos"}'>{latest_del:.2f}%</div>
        <div class='metric-sub'>All commercial banks</div>
      </div>
      <div class='metric-card'>
        <div class='metric-label'>Biz Loan Charge-offs</div>
        <div class='metric-value {"metric-neg" if latest_co > 1 else "metric-pos"}'>{latest_co:.2f}%</div>
        <div class='metric-sub'>All commercial banks</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # Industrial Production
    st.markdown("<div class='section-header'>Industrial Production</div>", unsafe_allow_html=True)
    ip_df = pd.DataFrame({
        "YoY":    indpro_yoy,
        "3MMA":   indpro_3mma_roc,
        "12MMA":  indpro.rolling(12).mean().pct_change(12) * 100,
    }).dropna()
    yrs_indpro = years_control("Years", 10, "yrs_indpro")
    start = ip_df.index.max() - pd.DateOffset(years=yrs_indpro)
    ip_f  = ip_df[ip_df.index >= start]

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.bar(ip_f.index, ip_f["YoY"],   color="#1a3a6b", width=20, alpha=0.6,
           label=f"YoY: {ip_f.index.max().strftime('%b')} @ {ip_f['YoY'].iloc[-1]:.1f}%")
    ax.plot(ip_f.index, ip_f["3MMA"],  color="#b91c1c", lw=2,
            label=f"3MMA YoY: {ip_f.index.max().strftime('%b')} @ {ip_f['3MMA'].iloc[-1]:.1f}%")
    ax.plot(ip_f.index, ip_f["12MMA"], color="#1e7d32", lw=2,
            label=f"12MMA YoY: {ip_f.index.max().strftime('%b')} @ {ip_f['12MMA'].iloc[-1]:.1f}%")
    ax.set_ylim(-15, 15)
    plot_recessions(ax, usrec, start)
    ax.axhline(0, color=AXIS_COLOR, lw=0.8)
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.0f}%'))
    ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
    plt.xticks(rotation=45)
    style_fig(fig, [ax])
    legend_style(ax)
    fig.suptitle(f"Industrial Production — YoY % Change ({yrs_indpro} Years)")
    plt.tight_layout()
    st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
    st.pyplot(fig)
    st.markdown("</div>", unsafe_allow_html=True)
    plt.close(fig)

    # New Orders + PPI side by side
    st.markdown("<div class='section-header'>New Orders & Producer Prices</div>", unsafe_allow_html=True)
    col1, col2 = st.columns(2)

    with col1:
        no_df = pd.DataFrame({"3MMA YoY": neworder_3mma_y, "12MMA YoY": neworder_12mma_y}).dropna()
        yrs_neworders = years_control("Years", 10, "yrs_neworders")
        start = no_df.index.max() - pd.DateOffset(years=yrs_neworders)
        no_f  = no_df[no_df.index >= start]
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot(no_f.index, no_f["3MMA YoY"],  color="#1a3a6b", lw=2,
                label=f"New Orders 3MMA YoY: {no_f.index.max().strftime('%b')} @ {no_f['3MMA YoY'].iloc[-1]:.1f}%")
        ax.plot(no_f.index, no_f["12MMA YoY"], color="#b91c1c", lw=2,
                label=f"New Orders 12MMA YoY: {no_f.index.max().strftime('%b')} @ {no_f['12MMA YoY'].iloc[-1]:.1f}%")
        plot_recessions(ax, usrec, start)
        ax.axhline(0, color=AXIS_COLOR, lw=0.8)
        ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.0f}%'))
        ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
        plt.xticks(rotation=45)
        style_fig(fig, [ax])
        legend_style(ax)
        fig.suptitle(f"Manufacturers New Orders — YoY")
        plt.tight_layout()
        st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
        st.pyplot(fig)
        st.markdown("</div>", unsafe_allow_html=True)
        plt.close(fig)

    with col2:
        ppi_df = pd.DataFrame({"PPI YoY": ppi_yoy, "Core PPI YoY": ppi_core_yoy}).dropna()
        yrs_ppi = years_control("Years", 10, "yrs_ppi")
        start  = ppi_df.index.max() - pd.DateOffset(years=yrs_ppi)
        ppi_f  = ppi_df[ppi_df.index >= start]
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot(ppi_f.index, ppi_f["PPI YoY"],      color="#1a3a6b", lw=2,
                label=f"PPI: {ppi_f.index.max().strftime('%b')} @ {ppi_f['PPI YoY'].iloc[-1]:.1f}%")
        ax.plot(ppi_f.index, ppi_f["Core PPI YoY"], color="#b91c1c", lw=2,
                label=f"Core PPI: {ppi_f.index.max().strftime('%b')} @ {ppi_f['Core PPI YoY'].iloc[-1]:.1f}%")
        plot_recessions(ax, usrec, start)
        ax.axhline(0, color=AXIS_COLOR, lw=0.8)
        ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.0f}%'))
        ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
        plt.xticks(rotation=45)
        style_fig(fig, [ax])
        legend_style(ax)
        fig.suptitle(f"Producer Prices — YoY")
        plt.tight_layout()
        st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
        st.pyplot(fig)
        st.markdown("</div>", unsafe_allow_html=True)
        plt.close(fig)

    # New Orders, Shipments & Unfilled Orders — Real (PPI-deflated), Nondefense Capital Goods Ex-Aircraft
    st.markdown("<div class='section-header'>Nondefense Capital Goods Ex-Aircraft — Real (PPI-Deflated)</div>", unsafe_allow_html=True)
    st.caption(
        "New Orders (NEWORDER) and Shipments (ANXAVS), both Nondefense Capital Goods Excluding "
        "Aircraft, are deflated by PCUOMFGOMFG (nominal ÷ index/100) and shown as YoY % change; "
        "Unfilled Orders (AMTMUO) is deflated the same way but shown as a real level on the right axis."
    )
    anxavs      = D["anxavs"]
    amtmuo      = D["amtmuo"]
    pcuomfgomfg = D["pcuomfgomfg"]

    neworder_real_yoy = (neworder / (pcuomfgomfg / 100)).pct_change(12) * 100
    anxavs_real_yoy    = (anxavs   / (pcuomfgomfg / 100)).pct_change(12) * 100
    amtmuo_real        = amtmuo    / (pcuomfgomfg / 100)

    c1_df = pd.DataFrame({
        "New Orders Real YoY":     neworder_real_yoy,
        "Shipments Real YoY":      anxavs_real_yoy,
        "Unfilled Orders Real":    amtmuo_real,
    }).dropna()
    if c1_df.empty:
        st.warning(
            "Not enough overlapping data to build this chart. Observations loaded — "
            f"NEWORDER: {neworder.dropna().shape[0]}, ANXAVS: {anxavs.dropna().shape[0]}, "
            f"AMTMUO: {amtmuo.dropna().shape[0]}, PCUOMFGOMFG: {pcuomfgomfg.dropna().shape[0]}. "
            "A count of 0 means that FRED series failed to load or the ticker may be invalid — "
            "check for a \"Could not load ...\" warning above."
        )
    else:
        yrs_c1 = years_control("Years", 10, "yrs_neworder_real")
        start = c1_df.index.max() - pd.DateOffset(years=yrs_c1)
        c1_f = c1_df[c1_df.index >= start]

        fig, ax1 = plt.subplots(figsize=(12, 4))
        ax1.plot(c1_f.index, c1_f["New Orders Real YoY"], color="#1a3a6b", lw=2,
                 label=f"New Orders (Real) YoY: {c1_f.index.max().strftime('%b')} @ {c1_f['New Orders Real YoY'].iloc[-1]:.1f}%")
        ax1.plot(c1_f.index, c1_f["Shipments Real YoY"], color="#b91c1c", lw=2,
                 label=f"Shipments (Real) YoY: {c1_f.index.max().strftime('%b')} @ {c1_f['Shipments Real YoY'].iloc[-1]:.1f}%")
        ax1.axhline(0, color=AXIS_COLOR, lw=0.8)
        ax1.set_ylabel("YoY % Change (Real)", color=TEXT_COLOR)
        ax1.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.0f}%'))

        ax2 = ax1.twinx()
        ax2.plot(c1_f.index, c1_f["Unfilled Orders Real"], color="#1e7d32", lw=2,
                 label=f"Unfilled Orders (Real): {c1_f.index.max().strftime('%b')} @ {c1_f['Unfilled Orders Real'].iloc[-1]:,.1f}")
        ax2.set_ylabel("Unfilled Orders (Real Level)", color="#1e7d32")
        ax2.tick_params(axis='y', labelcolor="#1e7d32", labelsize=8)

        plot_recessions(ax1, usrec, start)
        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax2.legend(lines1 + lines2, labels1 + labels2, loc="upper left",
                   facecolor="#ffffff", edgecolor=AXIS_COLOR, labelcolor=TEXT_COLOR, fontsize=8)
        plt.xticks(rotation=45)
        style_fig(fig, [ax1, ax2])
        ax2.set_facecolor(CHART_BG)
        fig.suptitle(f"Nondefense Capital Goods Ex-Aircraft — Real, PPI-Deflated ({yrs_c1} Years)")
        plt.tight_layout()
        st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
        st.pyplot(fig)
        st.markdown("</div>", unsafe_allow_html=True)
        plt.close(fig)

    # Manufacturing Cycle and Inventory Stress
    st.markdown("<div class='section-header'>Manufacturing Cycle and Inventory Stress</div>", unsafe_allow_html=True)
    st.caption(
        "Total Manufacturers' Inventories-to-Shipments Ratio (MNFCTRISA) on the left axis vs. "
        "Finished Goods (AMTMFI) and Work-in-Process (AMTMWI) Inventories on the right axis."
    )
    mnfctrisa = D["mnfctrisa"]
    amtmfi    = D["amtmfi"]
    amtmwi    = D["amtmwi"]

    c2_df = pd.DataFrame({
        "Inventories/Shipments Ratio": mnfctrisa,
        "Finished Goods Inventories":  amtmfi,
        "Work-in-Process Inventories": amtmwi,
    }).dropna()
    if c2_df.empty:
        st.warning(
            "Not enough overlapping data to build this chart. Observations loaded — "
            f"MNFCTRISA: {mnfctrisa.dropna().shape[0]}, AMTMFI: {amtmfi.dropna().shape[0]}, "
            f"AMTMWI: {amtmwi.dropna().shape[0]}. A count of 0 means that FRED series failed "
            "to load or the ticker may be invalid — check for a \"Could not load ...\" warning above."
        )
    else:
        yrs_c2 = years_control("Years", 10, "yrs_mfg_cycle")
        start = c2_df.index.max() - pd.DateOffset(years=yrs_c2)
        c2_f = c2_df[c2_df.index >= start]

        fig, ax1 = plt.subplots(figsize=(12, 4))
        ax1.plot(c2_f.index, c2_f["Inventories/Shipments Ratio"], color="#1a3a6b", lw=2,
                 label=f"Inventories/Shipments Ratio: {c2_f.index.max().strftime('%b')} @ {c2_f['Inventories/Shipments Ratio'].iloc[-1]:.2f}")
        ax1.set_ylabel("Inventories/Shipments Ratio", color=TEXT_COLOR)
        ax1.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.2f}'))

        ax2 = ax1.twinx()
        ax2.plot(c2_f.index, c2_f["Finished Goods Inventories"], color="#b91c1c", lw=2,
                 label=f"Finished Goods Inventories: {c2_f.index.max().strftime('%b')} @ {c2_f['Finished Goods Inventories'].iloc[-1]:,.0f}")
        ax2.plot(c2_f.index, c2_f["Work-in-Process Inventories"], color="#1e7d32", lw=2,
                 label=f"Work-in-Process Inventories: {c2_f.index.max().strftime('%b')} @ {c2_f['Work-in-Process Inventories'].iloc[-1]:,.0f}")
        ax2.set_ylabel("Inventories ($M)", color=TEXT_COLOR)
        ax2.tick_params(axis='y', labelsize=8)

        plot_recessions(ax1, usrec, start)
        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax2.legend(lines1 + lines2, labels1 + labels2, loc="upper left",
                   facecolor="#ffffff", edgecolor=AXIS_COLOR, labelcolor=TEXT_COLOR, fontsize=8)
        plt.xticks(rotation=45)
        style_fig(fig, [ax1, ax2])
        ax2.set_facecolor(CHART_BG)
        fig.suptitle(f"Manufacturing Cycle and Inventory Stress ({yrs_c2} Years)")
        plt.tight_layout()
        st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
        st.pyplot(fig)
        st.markdown("</div>", unsafe_allow_html=True)
        plt.close(fig)

    # PMI — local files
    st.markdown("<div class='section-header'>Purchasing Managers Index</div>", unsafe_allow_html=True)
    pmi_man_raw = load_local_file("ISMPMI.csv", "csv")
    pmi_serv_raw= load_local_file("ism_services_timeseries.csv", "csv")

    if pmi_man_raw is not None and pmi_serv_raw is not None:
        pmi_man_raw["Date"] = pd.to_datetime(pmi_man_raw["Date"], format="%m/%d/%y")
        pmi_man_raw["Date"] = pmi_man_raw["Date"].apply(
            lambda x: x - pd.DateOffset(years=100) if x.year > pd.Timestamp.now().year else x)
        pmi_man = pmi_man_raw.set_index("Date")

        pmi_serv_raw["Mon_Beg_Date"] = pd.to_datetime(pmi_serv_raw["Mon_Beg_Date"], format="mixed", dayfirst=False)
        pmi_serv = pmi_serv_raw.set_index("Mon_Beg_Date").sort_index()
        pmi_serv.index.name = "Date"
        pmi_serv = pmi_serv.rename(columns={"ISM_Services_PMI": "PMISERV"})
        pmi_serv = pmi_serv[pmi_serv.index.notna()]

        common_end = min(pmi_man.index.max(), pmi_serv.index.max())
        yrs_pmi = years_control("Years", 10, "yrs_pmi")
        start = common_end - pd.DateOffset(years=yrs_pmi)
        pmi_man_f  = pmi_man[pmi_man.index >= start]
        pmi_serv_f = pmi_serv[pmi_serv.index >= start]

        fig, ax = plt.subplots(figsize=(12, 4))
        ax.plot(pmi_man_f.index,  pmi_man_f["NAPMPMI"],   color="#1a3a6b", lw=2,
                label=f"PMI Mfg: {pmi_man_f.index.max().strftime('%b')} @ {pmi_man_f['NAPMPMI'].iloc[-1]:.1f}")
        ax.plot(pmi_serv_f.index, pmi_serv_f["PMISERV"], color="#b91c1c", lw=2,
                label=f"PMI Services: {pmi_serv_f.index.max().strftime('%b')} @ {pmi_serv_f['PMISERV'].iloc[-1]:.1f}")
        ax.axhline(50, color="#b8860b", lw=1, linestyle="--", alpha=0.8, label="50 = Neutral")
        ax.set_ylim(40, 70)
        plot_recessions(ax, usrec, start)
        ax.axhline(0, color=AXIS_COLOR, lw=0.8)
        ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
        plt.xticks(rotation=45)
        style_fig(fig, [ax])
        legend_style(ax)
        fig.suptitle(f"ISM PMI — Manufacturing & Services ({yrs_pmi} Years)")
        plt.tight_layout()
        st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
        st.pyplot(fig)
        st.markdown("</div>", unsafe_allow_html=True)
        plt.close(fig)
    else:
        st.info("ℹ️  PMI data not found. Place `ISMPMI.csv` and `ism_services_timeseries.csv` in the `data/` folder.")

    # Delinquencies & Charge-offs
    st.markdown("<div class='section-header'>Credit Quality — Business Loans</div>", unsafe_allow_html=True)
    del_df = pd.DataFrame({"Delinquency Rate": delinq, "Charge-Off Rate": chargeoff})
    del_df.index = del_df.index + pd.offsets.QuarterEnd(0)
    del_df = del_df.dropna()
    yrs_delinq = years_control("Years", 20, "yrs_delinq")
    start  = del_df.index.max() - pd.DateOffset(years=yrs_delinq)
    del_f  = del_df[del_df.index >= start]

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(del_f.index, del_f["Delinquency Rate"], color="#1a3a6b", lw=2,
            label=f"Delinquency Rate: Q{del_f.index.max().quarter} @ {del_f['Delinquency Rate'].iloc[-1]:.2f}%")
    ax.plot(del_f.index, del_f["Charge-Off Rate"],  color="#b91c1c", lw=2,
            label=f"Charge-Off Rate: Q{del_f.index.max().quarter} @ {del_f['Charge-Off Rate'].iloc[-1]:.2f}%")
    ax.fill_between(del_f.index, del_f["Delinquency Rate"], del_f["Charge-Off Rate"],
                    alpha=0.08, color="#b8860b")
    plot_recessions(ax, usrec, start)
    ax.axhline(0, color=AXIS_COLOR, lw=0.8)
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.1f}%'))
    ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
    plt.xticks(rotation=45)
    style_fig(fig, [ax])
    legend_style(ax)
    fig.suptitle(f"Business Loan Delinquency & Charge-Off Rates — All Commercial Banks ({yrs_delinq} Years)")
    plt.tight_layout()
    st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
    st.pyplot(fig)
    st.markdown("</div>", unsafe_allow_html=True)
    plt.close(fig)

# ════════════════════════════════════════════════════════════════════════════════
# SECTION 4 — S&P 500 REVENUE & EARNINGS GROWTH
# ════════════════════════════════════════════════════════════════════════════════
elif section == "📈  S&P 500 Growth":

    st.caption(
        "Revenue & earnings growth pulled live from company income statements via `yfinance`, "
        "mapped to current S&P 500 constituents (Wikipedia, cached daily with an offline fallback "
        "list). Pulling all ~500 tickers on every load would be slow and risks Yahoo Finance rate "
        "limits, so the index-wide view runs on a random sample instead."
    )

    constituents = load_sp500_constituents()
    if constituents.empty:
        st.error("Could not load the S&P 500 constituent list.")
        st.stop()

    tab_index, tab_company = st.tabs(["📊  Index-Wide Trends", "🔍  Company Deep Dive"])

    # ── Index-wide aggregate trend ──
    with tab_index:
        st.markdown("<div class='section-header'>Aggregate S&P 500 Growth Trend</div>", unsafe_allow_html=True)
        st.caption(
            "Revenue, EBITDA, and net income are summed across a live sample of S&P 500 constituents "
            "for each fiscal year, then compared year-over-year — a value-weighted proxy for aggregate "
            "corporate America growth, not a median of individual company growth rates. EBITDA coverage "
            "runs lower than Revenue/Net Income since it isn't a standard line item for financials and "
            "some other sectors. A proxy for economic growth, not a substitute for GDP data."
        )
        col_a, col_b = st.columns([3, 1])
        with col_a:
            sample_n = st.slider("Sample size (# of S&P 500 companies)", 10, 150, 40, step=10,
                                  key="sp500_sample_n")
        with col_b:
            st.markdown("<br>", unsafe_allow_html=True)
            run = st.button("Run analysis", use_container_width=True)

        if run:
            st.session_state["sp500_growth_trend"] = aggregate_sp500_trend(constituents, sample_n)

        result = st.session_state.get("sp500_growth_trend")
        if result is None:
            st.info("Choose a sample size and click **Run analysis** to pull live financials.")
        else:
            growth_df, failed, attempted = result
            if growth_df.empty:
                st.warning("No usable financial data returned for this sample — try running again.")
            else:
                chart_df = growth_df.pivot(index="FiscalYear", columns="Metric", values="YoY Growth").sort_index()
                n_df = growth_df.pivot(index="FiscalYear", columns="Metric", values="N").sort_index()
                latest_year = chart_df.index.max()

                metric_labels = {"Revenue": "Revenue Growth YoY", "EBITDA": "EBITDA Growth YoY",
                                  "Earnings": "Net Income Growth YoY"}
                cards = []
                for metric, label in metric_labels.items():
                    val = chart_df[metric].get(latest_year) if metric in chart_df.columns else np.nan
                    n_val = n_df[metric].get(latest_year) if metric in n_df.columns else None
                    n = 0 if n_val is None or (isinstance(n_val, float) and np.isnan(n_val)) else int(n_val)
                    cards.append(f"""
                      <div class='metric-card'>
                        <div class='metric-label'>{label}</div>
                        <div class='metric-value {_pct_class(val)}'>{_fmt_pct(val)}</div>
                        <div class='metric-sub'>FY{latest_year} · {n} companies</div>
                      </div>""")
                st.markdown(f"<div class='metric-row'>{''.join(cards)}</div>", unsafe_allow_html=True)
                st.caption(f"Sample: {attempted - failed} of {attempted} companies had usable statement data.")

                colors = {"Revenue": "#1a3a6b", "EBITDA": "#b8860b", "Earnings": "#b91c1c"}
                fig, ax = plt.subplots(figsize=(12, 4))
                plotted = False
                for metric, label in metric_labels.items():
                    if metric not in chart_df.columns:
                        continue
                    series = chart_df[metric].dropna()
                    if series.empty:
                        continue
                    plotted = True
                    ax.plot(series.index.astype(str), series.values, marker="o", lw=2,
                            color=colors[metric],
                            label=f"{label}: FY{series.index[-1]} @ {series.iloc[-1]:+.1f}%")
                if plotted:
                    ax.axhline(0, color=AXIS_COLOR, lw=0.8)
                    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.0f}%'))
                    ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
                    style_fig(fig, [ax])
                    legend_style(ax)
                    fig.suptitle("S&P 500 Aggregate YoY Growth — Revenue, EBITDA & Net Income")
                    plt.tight_layout()
                    st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
                    st.pyplot(fig)
                    st.markdown("</div>", unsafe_allow_html=True)
                else:
                    st.warning("Not enough overlapping fiscal years in this sample to chart a trend — try a larger sample.")
                plt.close(fig)

                with st.expander("Underlying aggregate figures"):
                    st.dataframe(
                        chart_df.rename(columns=metric_labels).style.format("{:+.1f}%", na_rep="N/A"),
                        use_container_width=True,
                    )

    # ── Single-company deep dive ──
    with tab_company:
        st.markdown("<div class='section-header'>Company Financial Trends</div>", unsafe_allow_html=True)
        ordered = constituents.sort_values("Symbol")
        options = (ordered["Symbol"] + " — " + ordered["Security"]).tolist()
        choice = st.selectbox("Company", options, index=0, key="sp500_company_choice")
        ticker = choice.split(" — ")[0]

        fin = fetch_company_financials(ticker)
        if fin is None:
            st.warning(f"No financial statement data available for {ticker}.")
        else:
            m = growth_metrics(fin)
            st.markdown(f"""
            <div class='metric-row'>
              <div class='metric-card'>
                <div class='metric-label'>Revenue Growth YoY</div>
                <div class='metric-value {_pct_class(m["rev_yoy"])}'>{_fmt_pct(m["rev_yoy"])}</div>
                <div class='metric-sub'>Latest FY vs. prior</div>
              </div>
              <div class='metric-card'>
                <div class='metric-label'>Earnings Growth YoY</div>
                <div class='metric-value {_pct_class(m["earn_yoy"])}'>{_fmt_pct(m["earn_yoy"])}</div>
                <div class='metric-sub'>Net income, latest FY vs. prior</div>
              </div>
              <div class='metric-card'>
                <div class='metric-label'>Revenue CAGR ({m["years"]}Y)</div>
                <div class='metric-value {_pct_class(m["rev_cagr"])}'>{_fmt_pct(m["rev_cagr"])}</div>
                <div class='metric-sub'>Annualized</div>
              </div>
              <div class='metric-card'>
                <div class='metric-label'>Earnings CAGR ({m["years"]}Y)</div>
                <div class='metric-value {_pct_class(m["earn_cagr"])}'>{_fmt_pct(m["earn_cagr"])}</div>
                <div class='metric-sub'>Annualized</div>
              </div>
            </div>
            """, unsafe_allow_html=True)

            fin_yoy = fin.pct_change() * 100
            fin_labels = [d.strftime("%Y") if hasattr(d, "strftime") else str(d) for d in fin.index]

            def _combo_chart(col_name, color, title):
                fig, ax1 = plt.subplots(figsize=(12, 4))
                ax1.bar(fin_labels, fin[col_name] / 1e9, color=color, alpha=0.6, label=f"{col_name} ($B)")
                ax1.set_ylabel(f"{col_name} ($B)", color=TEXT_COLOR)
                ax2 = ax1.twinx()
                ax2.plot(fin_labels, fin_yoy[col_name], color="#b91c1c", lw=2, marker="o", label="YoY Growth %")
                ax2.axhline(0, color=AXIS_COLOR, lw=0.8)
                ax2.set_ylabel("YoY Growth (%)", color="#b91c1c")
                ax2.tick_params(axis='y', labelcolor="#b91c1c", labelsize=8)
                lines1, labels1 = ax1.get_legend_handles_labels()
                lines2, labels2 = ax2.get_legend_handles_labels()
                ax2.legend(lines1 + lines2, labels1 + labels2, loc="upper left",
                           facecolor="#ffffff", edgecolor=AXIS_COLOR, labelcolor=TEXT_COLOR, fontsize=8)
                style_fig(fig, [ax1, ax2])
                ax2.set_facecolor(CHART_BG)
                fig.suptitle(f"{ticker} — {title}")
                plt.tight_layout()
                st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
                st.pyplot(fig)
                st.markdown("</div>", unsafe_allow_html=True)
                plt.close(fig)

            _combo_chart("Revenue",  "#1a3a6b", "Annual Revenue & YoY Growth")
            _combo_chart("Earnings", "#14532d", "Annual Net Income & YoY Growth")

# ════════════════════════════════════════════════════════════════════════════════
# SECTION 5 — OTHER INDICATORS
# ════════════════════════════════════════════════════════════════════════════════
elif section == "📐  Other Indicators":

    m2           = D["m2"]
    cpi          = D["cpi"]
    productivity = D["productivity"]
    employ_level = D["employ_level"]
    gdp          = D["gdp"]

    m2_yoy       = m2.pct_change(12)  * 100
    cpi_yoy      = cpi.pct_change(12, fill_method=None) * 100
    gdp_yoy      = gdp.pct_change(4)  * 100
    prod_yoy     = productivity.pct_change(4) * 100
    emp_lev_q    = employ_level.resample("QS").last().dropna()
    emp_lev_yoy  = emp_lev_q.pct_change(4) * 100

    latest_m2  = m2_yoy.dropna().iloc[-1]
    latest_cpi = cpi_yoy.dropna().iloc[-1]
    latest_prod= prod_yoy.dropna().iloc[-1]
    latest_emp = emp_lev_yoy.dropna().iloc[-1]

    st.markdown(f"""
    <div class='metric-row'>
      <div class='metric-card'>
        <div class='metric-label'>M2 Money Supply YoY</div>
        <div class='metric-value {"metric-pos" if latest_m2 > 0 else "metric-neg"}'>{latest_m2:+.1f}%</div>
        <div class='metric-sub'>Monetary aggregate</div>
      </div>
      <div class='metric-card'>
        <div class='metric-label'>CPI YoY</div>
        <div class='metric-value {"metric-neg" if latest_cpi > 3 else "metric-pos"}'>{latest_cpi:.1f}%</div>
        <div class='metric-sub'>Consumer inflation</div>
      </div>
      <div class='metric-card'>
        <div class='metric-label'>Labor Productivity YoY</div>
        <div class='metric-value {"metric-pos" if latest_prod > 0 else "metric-neg"}'>{latest_prod:+.1f}%</div>
        <div class='metric-sub'>Output per hour</div>
      </div>
      <div class='metric-card'>
        <div class='metric-label'>Employment Level YoY</div>
        <div class='metric-value {"metric-pos" if latest_emp > 0 else "metric-neg"}'>{latest_emp:+.1f}%</div>
        <div class='metric-sub'>Civilian employed</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # M2 vs CPI
    st.markdown("<div class='section-header'>M2 Money Supply vs. CPI</div>", unsafe_allow_html=True)
    m2_df = pd.DataFrame({"M2 YoY": m2_yoy, "CPI YoY": cpi_yoy}).dropna()
    yrs_m2 = years_control("Years", 5, "yrs_m2")
    start = m2_df.index.max() - pd.DateOffset(years=yrs_m2)
    m2_f  = m2_df[m2_df.index >= start]

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(m2_f.index, m2_f["M2 YoY"],  color="#1a3a6b", lw=2,
            label=f"M2 YoY: {m2_f.index.max().strftime('%b')} @ {m2_f['M2 YoY'].iloc[-1]:.1f}%")
    ax.plot(m2_f.index, m2_f["CPI YoY"], color="#b91c1c", lw=2,
            label=f"CPI YoY: {m2_f.index.max().strftime('%b')} @ {m2_f['CPI YoY'].iloc[-1]:.1f}%")
    plot_recessions(ax, usrec, start)
    ax.axhline(0, color=AXIS_COLOR, lw=0.8)
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.0f}%'))
    ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
    plt.xticks(rotation=45)
    style_fig(fig, [ax])
    legend_style(ax)
    fig.suptitle(f"M2 Money Supply vs. CPI — YoY ({yrs_m2} Years)")
    plt.tight_layout()
    st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
    st.pyplot(fig)
    st.markdown("</div>", unsafe_allow_html=True)
    plt.close(fig)

    # Potential GDP Components
    st.markdown("<div class='section-header'>Potential GDP Components</div>", unsafe_allow_html=True)
    pot_df = pd.DataFrame({
        "GDP YoY":          gdp_yoy,
        "Productivity YoY": prod_yoy,
        "Employment YoY":   emp_lev_yoy,
    }).dropna()
    yrs_potgdp = years_control("Years", 10, "yrs_potgdp")
    start = pot_df.index.max() - pd.DateOffset(years=yrs_potgdp)
    pot_f = pot_df[pot_df.index >= start]

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.bar(pot_f.index, pot_f["GDP YoY"], color="#1a3a6b", width=60, alpha=0.5,
           label=f"GDP YoY: Q{pot_f.index.max().quarter} @ {pot_f['GDP YoY'].iloc[-1]:.1f}%")
    ax.plot(pot_f.index, pot_f["Productivity YoY"], color="#1e7d32", lw=2,
            label=f"Productivity YoY: Q{pot_f.index.max().quarter} @ {pot_f['Productivity YoY'].iloc[-1]:.1f}%")
    ax.plot(pot_f.index, pot_f["Employment YoY"],   color="#b91c1c", lw=2,
            label=f"Employment Level YoY: Q{pot_f.index.max().quarter} @ {pot_f['Employment YoY'].iloc[-1]:.1f}%")
    plot_recessions(ax, usrec, start)
    ax.axhline(0, color=AXIS_COLOR, lw=0.8)
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter('{x:.0f}%'))
    ax.tick_params(axis='y', right=True, labelright=True, left=True, direction='inout')
    plt.xticks(rotation=45)
    style_fig(fig, [ax])
    legend_style(ax)
    fig.suptitle(f"Potential GDP Components — YoY ({yrs_potgdp} Years)")
    plt.tight_layout()
    st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
    st.pyplot(fig)
    st.markdown("</div>", unsafe_allow_html=True)
    plt.close(fig)

    # Employment diffusion — FRED
    st.markdown("<div class='section-header'>Employment Diffusion</div>", unsafe_allow_html=True)
    diffusion = D["employ_diffusion"]
    employ    = D["employ"]
    emp_chg   = employ.diff(1)
    emp_3mma  = emp_chg.rolling(3).mean()
    df_d = pd.DataFrame({
        "Job Growth":  emp_chg,
        "3MMA":        emp_3mma,
        "Diffusion":   diffusion,
    })
    yrs_diffusion = years_control("Years", 3, "yrs_diffusion")
    start = df_d.index.max() - pd.DateOffset(years=yrs_diffusion)
    df_d_f = df_d[df_d.index >= start].dropna(subset=["Job Growth"])

    fig, ax1 = plt.subplots(figsize=(12, 4))
    ax1.bar(df_d_f.index, df_d_f["Job Growth"], color="#1a3a6b", width=20, alpha=0.5,
            label=f"Job Growth: {df_d_f['Job Growth'].dropna().index[-1].strftime('%b')} @ {df_d_f['Job Growth'].dropna().iloc[-1]:,.0f}")
    ax1.plot(df_d_f.index, df_d_f["3MMA"], color="#1a3a6b", lw=2,
             label=f"3MMA: {df_d_f['3MMA'].dropna().index[-1].strftime('%b')} @ {df_d_f['3MMA'].dropna().iloc[-1]:,.0f}")
    ax1.set_ylabel("Employment Change (000s)", color=TEXT_COLOR)
    ax2 = ax1.twinx()
    ax2.plot(df_d_f.index, df_d_f["Diffusion"], color="#b91c1c", lw=2,
             label=f"6-Mo Diffusion: {df_d_f['Diffusion'].dropna().index[-1].strftime('%b')} @ {df_d_f['Diffusion'].dropna().iloc[-1]:.1f}%")
    ax2.axhline(50, color="#b8860b", lw=1, linestyle="--", alpha=0.8, label="50 = Neutral")
    ax2.set_ylabel("Diffusion Index (%)", color="#b91c1c")
    ax2.tick_params(axis='y', labelcolor="#b91c1c", labelsize=8)
    plot_recessions(ax1, usrec, start)
    ax1.axhline(0, color=AXIS_COLOR, lw=0.8)
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax2.legend(lines1 + lines2, labels1 + labels2, loc="upper right",
               facecolor="#ffffff", edgecolor=AXIS_COLOR,
               labelcolor=TEXT_COLOR, fontsize=8)
    plt.xticks(rotation=45)
    style_fig(fig, [ax1, ax2])
    ax2.set_facecolor(CHART_BG)
    fig.suptitle(f"Employment Change & 6-Month Diffusion Index — Last {yrs_diffusion} Years")
    plt.tight_layout()
    st.markdown("<div class='chart-wrap'>", unsafe_allow_html=True)
    st.pyplot(fig)
    st.markdown("</div>", unsafe_allow_html=True)
    plt.close(fig)
