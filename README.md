# PolitEconomics

An interactive global economic and political data comparison tool. Compare indicators across countries side by side, in either snapshot or trend view.

---

## Quick Start

### 1. Prerequisites

- **Python 3.10 or later** — download from [python.org](https://python.org)
- An internet connection (to fetch data from World Bank and other APIs)

### 2. Set up a virtual environment

Open a terminal inside the `politeconomics/` folder and run:

```bash
# Create the virtual environment
python -m venv venv

# Activate it — on Windows:
venv\Scripts\activate

# Activate it — on macOS/Linux:
source venv/bin/activate
```

Your terminal prompt should now show `(venv)` at the start.

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. (Optional) Add a FRED API key

The app works without a FRED key — it uses the World Bank for all indicators in V1. If you want FRED indicators in the future, get a free key at [fred.stlouisfed.org](https://fred.stlouisfed.org/docs/api/api_key.html) and add it:

```bash
# Copy the example file
copy .env.example .env     # Windows
cp .env.example .env       # macOS/Linux

# Then edit .env and add your key:
# FRED_API_KEY=your_key_here
```

### 5. Run the server

```bash
python app.py
```

You should see:
```
============================================================
  PolitEconomics — starting local server
  Open http://localhost:5000 in your browser
============================================================
```

Open **http://localhost:5000** in your browser.

---

## How to use the app

1. **Select countries** — click "Add / change countries" to open the picker. Use the quick-select buttons (G7, G20, Nordic, etc.) or search and check individual countries. Click **Apply**.

2. **Choose a category** — pick one of the six indicator groups from the Category dropdown.

3. **Choose an indicator** — the Indicator dropdown filters to show only indicators in that category.

4. **Choose a view** — **Snapshot** shows the latest available value per country. **Trend** shows the last 10 years as a line chart.

5. **Click Compare** — data is fetched (or loaded from cache), and the chart and table appear below.

6. **Read the explainer** — click "What does this measure?" below the chart to expand a plain-English explanation of what the indicator means and why it matters.

---

## Project structure

```
politeconomics/
├── app.py                  # Flask web server and API endpoints
├── config.py               # Settings: API keys, URLs, cache TTL
├── requirements.txt        # Python dependencies
├── .env.example            # Template for your API keys (.env is gitignored)
│
├── data/                   # Data fetching modules
│   ├── indicators.py       # ALL indicator and country definitions live here
│   ├── cache_manager.py    # File-based JSON cache (24-hour TTL)
│   ├── world_bank.py       # World Bank Indicators API client
│   ├── fred.py             # FRED (St. Louis Fed) API client
│   └── oecd.py             # OECD SDMX API client
│
├── cache/                  # Auto-created; stores cached API responses as JSON
│
├── templates/
│   └── index.html          # Main HTML page
│
└── static/
    ├── css/style.css        # All styles (FT-inspired cream palette)
    └── js/
        ├── app.js          # Main frontend logic, API calls, state management
        ├── charts.js       # Chart.js configuration and rendering
        └── ui.js           # Country picker, chips, toggles, formatters
```

---

## Adding a new indicator

Open `data/indicators.py` and copy any existing indicator block. Add it to the `INDICATORS` list in the relevant category section. The only things you need:

- A **unique `id`** (lowercase, underscores, no spaces)
- A **World Bank indicator code** — search at [data.worldbank.org/indicator](https://data.worldbank.org/indicator)
- A plain-English **`explainer`** paragraph

The app picks it up automatically — no other files need changing.

---

## Data sources

| Source | What it provides | Key | Rate limits |
|--------|-----------------|-----|-------------|
| [World Bank](https://datahelpdesk.worldbank.org/) | ~200 countries, ~1000 indicators | None required | Generous |
| [FRED](https://fred.stlouisfed.org) | US-focused; some international series | Free key required | Generous |
| [OECD](https://data.oecd.org/api/) | 38 OECD members, tax/labour/trade | None required | Moderate |

All responses are cached locally for 24 hours (configurable in `config.py`). To force a refresh, call `POST /api/cache/clear` or delete the files in `cache/`.

---

## Deploying to a live domain (future)

This app is ready to deploy to any Python-compatible host. Recommended options:

- **Railway** — drag-and-drop deploy, free tier: [railway.app](https://railway.app)
- **Render** — similar to Railway: [render.com](https://render.com)
- **Heroku** — classic choice, has free tier: [heroku.com](https://heroku.com)

All you'll need to do is:
1. Add a `Procfile` with: `web: python app.py`
2. Set `FRED_API_KEY` as an environment variable in your host's dashboard
3. Push the code

For production, also add `gunicorn` to `requirements.txt` and update the `Procfile` to use it.
