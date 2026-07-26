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