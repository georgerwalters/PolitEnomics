"""
data/dashboard.py
-----------------
Country Dashboard: indicator definitions and data fetching.

All 11 indicators (6 Tier-1 headline + 5 Tier-2 structural) are defined here
with their World Bank codes, health-status thresholds, and display metadata.

Public API:
    fetch_dashboard_data(country_code) -> dict
"""

import requests

from data.cache_manager import get_cached, set_cached
from data.indicators    import COUNTRIES
from config             import WORLD_BANK_BASE_URL, FRED_BASE_URL, FRED_API_KEY, DATA_END_YEAR


# ─── FRED central-bank series IDs by country ─────────────────────────────────
# Countries not listed here fall back to the World Bank lending rate.
FRED_CENTRAL_BANK_SERIES = {
    "GB": "BOERUKM",         # Bank of England base rate
    "US": "FEDFUNDS",        # US Federal Funds rate
    "DE": "ECBDFR",          # ECB deposit facility rate (proxy for Germany/EU)
    "JP": "IRSTJPM193N",     # Bank of Japan policy rate
    "CA": "CANIRLTLT01STM",  # Bank of Canada overnight rate
}


# ─── Indicator definitions ────────────────────────────────────────────────────
# thresholds: list of (status, lo_inclusive, hi_exclusive) — first match wins.

DASHBOARD_INDICATORS = [

    # ── Tier 1: Headline (large numbers + sparklines) ────────────────────────

    {
        "id":                "inflation",
        "name":              "Inflation Rate",
        "wb_code":           "FP.CPI.TOTL.ZG",
        "unit":              "%",
        "tier":              1,
        "higher_is_better":  False,
        "thresholds": [
            ("red",    -999,  -1.0),   # deflation: concerning
            ("amber",  -1.0,   0.0),   # very low inflation: borderline
            ("green",   0.0,   3.0),   # healthy range
            ("amber",   3.0,   6.0),   # elevated: borderline
            ("red",     6.0,  999),    # high inflation: concerning
        ],
        "description": "Annual % change in consumer prices",
    },
    {
        "id":                "interest_rate",
        "name":              "Central Bank Rate",
        "wb_code":           None,     # fetched via FRED or WB fallback — see fetch_dashboard_data
        "_wb_fallback_code": "FR.INR.LEND",
        "unit":              "%",
        "tier":              1,
        "higher_is_better":  None,     # Neutral — context-dependent
        "thresholds": [
            ("amber", -999,   0.5),    # near-zero or negative: borderline
            ("green",  0.5,   7.0),    # broadly normal range
            ("amber",  7.0,  13.0),    # elevated
            ("red",   13.0,  999),     # very high: concerning
        ],
        "description": "Central bank policy rate (Bank of England, Fed, ECB, etc.)",
    },
    {
        "id":                "unemployment",
        "name":              "Unemployment Rate",
        "wb_code":           "SL.UEM.TOTL.ZS",
        "unit":              "%",
        "tier":              1,
        "higher_is_better":  False,
        "thresholds": [
            ("green",  0.0,  5.0),
            ("amber",  5.0,  8.0),
            ("red",    8.0, 999),
        ],
        "description": "Unemployed as % of the total labour force",
    },
    {
        "id":                "gdp_growth",
        "name":              "GDP Growth Rate",
        "wb_code":           "NY.GDP.MKTP.KD.ZG",
        "unit":              "%",
        "tier":              1,
        "higher_is_better":  True,
        "thresholds": [
            ("red",   -999,  0.0),
            ("amber",  0.0,  2.0),
            ("green",  2.0, 999),
        ],
        "description": "Annual GDP growth at constant prices",
    },
    {
        "id":                "govt_debt",
        "name":              "Government Debt",
        "wb_code":           "GC.DOD.TOTL.GD.ZS",
        "unit":              "% GDP",
        "tier":              1,
        "higher_is_better":  False,
        "thresholds": [
            ("green",   0.0,  60.0),   # EU Maastricht threshold
            ("amber",  60.0,  90.0),   # elevated but common
            ("red",    90.0,  999),    # Reinhart-Rogoff danger zone
        ],
        "description": "Central government debt as % of GDP",
    },
    {
        "id":                "current_account",
        "name":              "Current Account",
        "wb_code":           "BN.CAB.XOKA.GD.ZS",
        "unit":              "% GDP",
        "tier":              1,
        "higher_is_better":  True,
        "thresholds": [
            ("red",   -999,  -5.0),    # large deficit: concerning
            ("amber", -5.0,  -2.0),    # moderate deficit: borderline
            ("green", -2.0,   6.0),    # rough balance to moderate surplus
            ("amber",  6.0,  10.0),    # large surplus: borderline
            ("red",   10.0,  999),     # very large surplus: imbalance
        ],
        "description": "Current account balance as % of GDP",
    },

    # ── Tier 2: Structural (gauge dials) ────────────────────────────────────

    {
        "id":                "youth_unemployment",
        "name":              "Youth Unemployment",
        "wb_code":           "SL.UEM.1524.ZS",
        "unit":              "%",
        "tier":              2,
        "higher_is_better":  False,
        "thresholds": [
            ("green",  0.0, 10.0),
            ("amber", 10.0, 20.0),
            ("red",   20.0, 999),
        ],
        "gauge_max":  40.0,
        "description": "Unemployed 15–24 year olds as % of youth labour force",
    },
    {
        "id":                "gini",
        "name":              "Gini Coefficient",
        "wb_code":           "SI.POV.GINI",
        "unit":              "",
        "tier":              2,
        "higher_is_better":  False,
        "thresholds": [
            ("green",  0.0, 30.0),
            ("amber", 30.0, 40.0),
            ("red",   40.0, 999),
        ],
        "gauge_max":  65.0,
        "description": "Income inequality (0 = perfect equality, 100 = perfect inequality)",
    },
    {
        "id":                "tax_revenue",
        "name":              "Tax Revenue",
        "wb_code":           "GC.TAX.TOTL.GD.ZS",
        "unit":              "% GDP",
        "tier":              2,
        "higher_is_better":  None,
        "thresholds": [
            ("red",    0.0, 15.0),
            ("amber", 15.0, 20.0),
            ("green", 20.0, 35.0),
            ("amber", 35.0, 45.0),
            ("red",   45.0, 999),
        ],
        "gauge_max":  55.0,
        "description": "Tax revenues collected as % of GDP",
    },
    {
        "id":                "govt_spending",
        "name":              "Government Spending",
        "wb_code":           "GC.XPN.TOTL.GD.ZS",
        "unit":              "% GDP",
        "tier":              2,
        "higher_is_better":  None,
        "thresholds": [
            ("red",    0.0, 20.0),
            ("amber", 20.0, 25.0),
            ("green", 25.0, 45.0),
            ("amber", 45.0, 55.0),
            ("red",   55.0, 999),
        ],
        "gauge_max":  65.0,
        "description": "General government expenditure as % of GDP",
    },
    {
        "id":                "trade_openness",
        "name":              "Trade Openness",
        "wb_code":           None,           # computed as exports + imports
        "_wb_exports":       "NE.EXP.GNFS.ZS",
        "_wb_imports":       "NE.IMP.GNFS.ZS",
        "unit":              "% GDP",
        "tier":              2,
        "higher_is_better":  True,
        "thresholds": [
            ("red",    0.0,  30.0),
            ("amber", 30.0,  60.0),
            ("green", 60.0,  999),
        ],
        "gauge_max":  150.0,
        "description": "Total trade (exports + imports) as % of GDP",
    },
]


# ─── Health classification ────────────────────────────────────────────────────

def _classify(value, thresholds):
    """Return 'green', 'amber', or 'red' for a numeric value."""
    if value is None:
        return "neutral"
    for status, lo, hi in thresholds:
        if lo <= value < hi:
            return status
    return "neutral"


# ─── World Bank single-indicator fetch ───────────────────────────────────────

def _fetch_wb_series(country_code, wb_code, n_years=10):
    """
    Fetch up to n_years of annual data from the World Bank for one
    country + indicator.  Returns [{year, value}, ...] sorted ascending.
    """
    cache_key = f"dash_wb_{wb_code}_{country_code}_{n_years}"
    cached = get_cached(cache_key)
    if cached is not None:
        return cached

    start = DATA_END_YEAR - n_years + 1
    url = (
        f"{WORLD_BANK_BASE_URL}/country/{country_code}/indicator/{wb_code}"
        f"?format=json&date={start}:{DATA_END_YEAR}&per_page=100"
    )

    try:
        resp = requests.get(url, timeout=20)
        resp.raise_for_status()
        payload = resp.json()
    except Exception as exc:
        print(f"[Dashboard] WB fetch failed ({wb_code}, {country_code}): {exc}")
        return []

    if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
        return []

    series = []
    for entry in payload[1]:
        raw_val = entry.get("value")
        raw_dt  = entry.get("date")
        if raw_val is not None and raw_dt is not None:
            try:
                series.append({"year": int(raw_dt), "value": round(float(raw_val), 2)})
            except (ValueError, TypeError):
                pass

    series.sort(key=lambda x: x["year"])
    set_cached(cache_key, series)
    return series


# ─── FRED single-series fetch (for central bank rates) ───────────────────────

def _fetch_fred_series(country_code, fred_series_id, n_years=10):
    """
    Fetch up to n_years of annual data from FRED for one series.
    Returns [{year, value}, ...] sorted ascending, or [] on failure.
    """
    if not FRED_API_KEY:
        print(
            "[Dashboard] FRED_API_KEY is not set. Central bank rate data requires a free "
            "FRED API key. Get one at https://fred.stlouisfed.org/docs/api/api_key.html "
            "and add  FRED_API_KEY=your_key  to your .env file."
        )
        return []

    cache_key = f"dash_fred_{fred_series_id}_{n_years}"
    cached = get_cached(cache_key)
    if cached is not None:
        return cached

    start_year = DATA_END_YEAR - n_years + 1
    url = f"{FRED_BASE_URL}/series/observations"
    params = {
        "series_id":          fred_series_id,
        "api_key":            FRED_API_KEY,
        "file_type":          "json",
        "observation_start":  f"{start_year}-01-01",
        "observation_end":    f"{DATA_END_YEAR}-12-31",
        "frequency":          "a",
        "aggregation_method": "avg",
    }

    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        payload = resp.json()
    except Exception as exc:
        print(f"[Dashboard] FRED fetch failed ({fred_series_id}, {country_code}): {exc}")
        return []

    series = []
    for obs in payload.get("observations", []):
        val_str = obs.get("value", ".")
        if val_str == ".":
            continue
        try:
            series.append({"year": int(obs["date"][:4]), "value": round(float(val_str), 2)})
        except (ValueError, KeyError):
            continue

    series.sort(key=lambda x: x["year"])
    set_cached(cache_key, series)
    return series


# ─── Build one indicator result dict ─────────────────────────────────────────

def _build_result(ind, series):
    tier = ind["tier"]

    base = {
        "id":          ind["id"],
        "name":        ind["name"],
        "unit":        ind["unit"],
        "tier":        tier,
        "description": ind.get("description", ""),
        "value":       None,
        "year":        None,
        "status":      "neutral",
    }

    if not series:
        if tier == 2:
            base["gauge_max"] = ind.get("gauge_max", 100.0)
        return base

    latest   = series[-1]
    value    = latest["value"]
    year     = latest["year"]
    status   = _classify(value, ind["thresholds"])

    base.update({"value": value, "year": year, "status": status})

    if tier == 1:
        prev       = series[-2] if len(series) >= 2 else None
        prev_value = prev["value"] if prev else None
        prev_year  = prev["year"]  if prev else None
        change     = round(value - prev_value, 2) if prev_value is not None else None
        hib        = ind.get("higher_is_better")

        trend_good = None
        if change is not None and hib is not None:
            trend_good = (change > 0) if hib else (change < 0)

        # Last 5 non-null data points for sparkline
        sparkline = series[-6:] if len(series) >= 6 else series

        base.update({
            "prev_value":        prev_value,
            "prev_year":         prev_year,
            "change":            change,
            "trend_good":        trend_good,
            "higher_is_better":  hib,
            "sparkline":         sparkline,
        })

    if tier == 2:
        base["gauge_max"] = ind.get("gauge_max", 100.0)

    return base


# ─── Main public function ─────────────────────────────────────────────────────

def fetch_dashboard_data(country_code):
    """
    Return a full dashboard payload for one country.

    Shape:
    {
      "country":      "GB",
      "country_name": "United Kingdom",
      "tier1":        [<indicator>, ...],   # 6 headline stats
      "tier2":        [<indicator>, ...],   # 5 structural dials
    }
    """
    cache_key = f"dashboard_v2_{country_code}"
    cached = get_cached(cache_key)
    if cached is not None:
        return cached

    tier1, tier2 = [], []

    for ind in DASHBOARD_INDICATORS:
        if ind["id"] == "interest_rate":
            # Try FRED first, fall back to World Bank lending rate
            fred_id = FRED_CENTRAL_BANK_SERIES.get(country_code)
            series  = []
            if fred_id:
                series = _fetch_fred_series(country_code, fred_id, n_years=10)
            if not series:
                # World Bank fallback
                series = _fetch_wb_series(country_code, ind["_wb_fallback_code"], n_years=10)

        elif ind.get("wb_code") is not None:
            # Single-code indicator — fetch n_years=10 (Gini needs wider window)
            n = 12 if ind["id"] == "gini" else 10
            series = _fetch_wb_series(country_code, ind["wb_code"], n)

        else:
            # Trade openness = exports + imports (both as % GDP)
            exp = _fetch_wb_series(country_code, ind["_wb_exports"])
            imp = _fetch_wb_series(country_code, ind["_wb_imports"])
            exp_map = {p["year"]: p["value"] for p in exp}
            imp_map = {p["year"]: p["value"] for p in imp}
            common  = sorted(set(exp_map) & set(imp_map))
            series  = [{"year": y, "value": round(exp_map[y] + imp_map[y], 2)}
                       for y in common]

        item = _build_result(ind, series)

        if ind["tier"] == 1:
            tier1.append(item)
        else:
            tier2.append(item)

    country_info = COUNTRIES.get(country_code, {})
    result = {
        "country":      country_code,
        "country_name": country_info.get("name", country_code),
        "tier1":        tier1,
        "tier2":        tier2,
    }

    set_cached(cache_key, result)
    return result
