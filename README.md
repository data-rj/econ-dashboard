# econ-dashboard

A Streamlit dashboard of live macro and market data.

## Sections

- **US Economy** — GDP, inflation, employment, rates (FRED)
- **The Consumer** — spending, sentiment, credit
- **Corporate America** — industrial production, orders, PMI, credit quality
- **S&P 500 Growth** — revenue & earnings growth trends across S&P 500 constituents (Yahoo Finance via `yfinance`), with an index-wide sector snapshot and a per-company deep dive
- **Other Indicators** — money supply, productivity, employment diffusion

## Setup

```
pip install -r requirements.txt
```

Add a FRED API key to `.streamlit/secrets.toml`:

```
FRED_API_KEY = "your_key"
```

Then run:

```
streamlit run app.py
```

---

## Static dashboard (GitHub Pages) — `site/` + `pipeline/`

A fast, no-server version of the dashboard organised into four lenses (liquidity,
credit, inflation, output/labor). A GitHub Action pulls FRED on a schedule, computes the
transforms in Python, and publishes a static page with interactive Plotly charts, so
there is no cold start. The Streamlit `app.py` is unchanged.

```
pipeline/catalog.py      series + panel definitions (edit this to add indicators)
pipeline/transforms.py   YoY, annualized, 3/12 vs 12/12, 10Y z-score / percentile
pipeline/build.py        FRED fetch -> site/data/data.json
site/index.html          the dashboard (summary table, lens tabs, Plotly charts)
.github/workflows/pages.yml   daily build + deploy
```

**One-time setup**
1. Repo Settings > Secrets and variables > Actions > New secret: `FRED_API_KEY`.
2. Settings > Pages > Source: **GitHub Actions**.
3. Actions tab > "Build and deploy static dashboard" > Run workflow.

**Local test (no API key):**
```
pip install -r pipeline/requirements.txt
python pipeline/build.py --synthetic     # random data, for layout testing only
cd site && python -m http.server 8000
```
With a key: `FRED_API_KEY=... python pipeline/build.py`.

Notes: "Services ex-shelter" is a CPI-based proxy for supercore. The summary table's
percentile and regime use the trailing 10 years of each headline series. NEW badges mean
FRED updated that series within the last 7 days.
