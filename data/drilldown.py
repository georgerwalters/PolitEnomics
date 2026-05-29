"""
data/drilldown.py
-----------------
Drill-down panel: 30-year trend, composition/contextual breakdown,
and 10-country comparison for every Country Dashboard indicator.

Public API:
    fetch_drilldown_data(country_code, indicator_id) -> dict
"""

import requests

from data.cache_manager import get_cached, set_cached
from data.indicators    import COUNTRIES
from data.dashboard     import (
    DASHBOARD_INDICATORS,
    FRED_CENTRAL_BANK_SERIES,
    _fetch_fred_series,
)
from config import WORLD_BANK_BASE_URL, DATA_END_YEAR


# ── Constants ─────────────────────────────────────────────────────────────────

DASH_COUNTRY_CODES = ["GB", "US", "CN", "DE", "JP", "IN", "FR", "IT", "BR", "CA"]
TREND_YEARS        = 30

# Placeholder global events drawn as vertical dashed lines on the trend chart.
# The user can refine labels later.
GLOBAL_ANNOTATIONS = [
    {"year": 1997, "label": "Asian Financial Crisis"},
    {"year": 2000, "label": "Dot-com Bust"},
    {"year": 2008, "label": "Global Financial Crisis"},
    {"year": 2011, "label": "Eurozone Debt Crisis"},
    {"year": 2016, "label": "Brexit / Trump"},
    {"year": 2020, "label": "COVID-19"},
    {"year": 2022, "label": "Ukraine / Inflation Shock"},
]

# Primary World Bank code used for trend + comparison per indicator
_TREND_WB = {
    "inflation":          "FP.CPI.TOTL.ZG",
    "interest_rate":      "FR.INR.LEND",        # WB fallback; FRED used where available
    "unemployment":       "SL.UEM.TOTL.ZS",
    "gdp_growth":         "NY.GDP.MKTP.KD.ZG",
    "govt_debt":          "GC.DOD.TOTL.GD.ZS",
    "current_account":    "BN.CAB.XOKA.GD.ZS",
    "youth_unemployment": "SL.UEM.1524.ZS",
    "gini":               "SI.POV.GINI",
    "tax_revenue":        "GC.TAX.TOTL.GD.ZS",
    "govt_spending":      "GC.XPN.TOTL.GD.ZS",
    "trade_openness":     None,                 # computed: exports + imports
}

# Breakdown definitions — composition or contextual
BREAKDOWN_DEFS = {

    # ── Composition: pie / bar charts ─────────────────────────────────────

    "tax_revenue": {
        "type": "composition",
        "chart": "pie",
        "unit": "% of revenue",
        "components": [
            {"label": "Income & Profit Tax",  "wb_code": "GC.TAX.INTT.RV.ZS"},
            {"label": "Goods & Services Tax", "wb_code": "GC.TAX.GSRV.RV.ZS"},
            {"label": "Social Contributions", "wb_code": "GC.TAX.SOCL.RV.ZS"},
            {"label": "Trade Taxes",          "wb_code": "GC.TAX.IMPT.RV.ZS"},
        ],
        "has_other": True,
    },
    "govt_spending": {
        "type": "composition",
        "chart": "bar",
        "unit": "% of govt expenditure",
        "components": [
            {"label": "Health",    "wb_code": "SH.XPD.GHED.GE.ZS"},
            {"label": "Education", "wb_code": "SE.XPD.TOTL.GB.ZS"},
            {"label": "Military",  "wb_code": "MS.MIL.XPND.ZS"},
        ],
        "has_other": False,
        "note": "Figures are independent shares of govt expenditure. "
                "Remaining covers social protection, admin, and other.",
    },
    "current_account": {
        "type": "composition",
        "chart": "bar",
        "unit": "% of GDP",
        "components": [
            {"label": "Exports (goods & services)", "wb_code": "NE.EXP.GNFS.ZS"},
            {"label": "Imports (goods & services)", "wb_code": "NE.IMP.GNFS.ZS"},
        ],
        "has_other": False,
    },
    "trade_openness": {
        "type": "composition",
        "chart": "bar",
        "unit": "% of GDP",
        "components": [
            {"label": "Exports (goods & services)", "wb_code": "NE.EXP.GNFS.ZS"},
            {"label": "Imports (goods & services)", "wb_code": "NE.IMP.GNFS.ZS"},
        ],
        "has_other": False,
    },

    # ── Contextual: related stat tiles ────────────────────────────────────

    "inflation": {
        "type": "contextual",
        "stats": [
            {"label": "GDP Deflator Growth",  "wb_code": "NY.GDP.DEFL.KD.ZG", "unit": "%"},
            {"label": "Real Interest Rate",   "wb_code": "FR.INR.RINR",        "unit": "%"},
        ],
    },
    "interest_rate": {
        "type": "contextual",
        "stats": [
            {"label": "Real Interest Rate",   "wb_code": "FR.INR.RINR", "unit": "%"},
            {"label": "Lending Rate (WB)",    "wb_code": "FR.INR.LEND", "unit": "%"},
        ],
    },
    "unemployment": {
        "type": "contextual",
        "stats": [
            {"label": "Youth Unemployment",     "wb_code": "SL.UEM.1524.ZS",    "unit": "%"},
            {"label": "Long-term Unemployed",   "wb_code": "SL.UEM.LTRM.ZS",    "unit": "%"},
            {"label": "Female Unemployment",    "wb_code": "SL.UEM.TOTL.FE.ZS", "unit": "%"},
        ],
    },
    "gdp_growth": {
        "type": "contextual",
        "stats": [
            {"label": "GDP per Capita Growth", "wb_code": "NY.GDP.PCAP.KD.ZG", "unit": "%"},
            {"label": "GNI per Capita (PPP)",  "wb_code": "NY.GNP.PCAP.PP.KD", "unit": "Int'l $"},
            {"label": "Gross Savings",         "wb_code": "NY.GNS.ICTR.ZS",    "unit": "% GDP"},
        ],
    },
    "govt_debt": {
        "type": "contextual",
        "stats": [
            {"label": "Interest Payments",      "wb_code": "GC.XPN.INTP.RV.ZS", "unit": "% of revenue"},
            {"label": "External Debt Stock",    "wb_code": "DT.DOD.DECT.GN.ZS", "unit": "% of GNI"},
            {"label": "Cash Surplus / Deficit", "wb_code": "GC.BAL.CASH.GD.ZS", "unit": "% GDP"},
        ],
    },
    "gini": {
        "type": "contextual",
        "stats": [
            {"label": "Income Share, Top 10%",    "wb_code": "SI.DST.10TH.10",  "unit": "%"},
            {"label": "Income Share, Bottom 20%", "wb_code": "SI.DST.FRST.20",  "unit": "%"},
            {"label": "Poverty Rate ($2.15/day)", "wb_code": "SI.POV.DDAY",     "unit": "%"},
        ],
    },
    "youth_unemployment": {
        "type": "contextual",
        "stats": [
            {"label": "Male Youth Unemployment",    "wb_code": "SL.UEM.1524.MA.ZS", "unit": "%"},
            {"label": "Female Youth Unemployment",  "wb_code": "SL.UEM.1524.FE.ZS", "unit": "%"},
            {"label": "Total Unemployment Rate",    "wb_code": "SL.UEM.TOTL.ZS",    "unit": "%"},
        ],
    },
}


# ── World Bank helpers ────────────────────────────────────────────────────────

def _wb_series(country_code, wb_code, n_years):
    """Fetch n_years of annual WB data for one country + indicator."""
    cache_key = f"drill_wb_{wb_code}_{country_code}_{n_years}"
    cached = get_cached(cache_key)
    if cached is not None:
        return cached

    start = DATA_END_YEAR - n_years + 1
    url = (
        f"{WORLD_BANK_BASE_URL}/country/{country_code}/indicator/{wb_code}"
        f"?format=json&date={start}:{DATA_END_YEAR}&per_page=200"
    )
    try:
        resp = requests.get(url, timeout=20)
        resp.raise_for_status()
        payload = resp.json()
    except Exception as exc:
        print(f"[Drilldown] WB fetch failed ({wb_code}, {country_code}): {exc}")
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


def _wb_latest(country_code, wb_code):
    """Return most recent (value, year) from WB, or (None, None)."""
    series = _wb_series(country_code, wb_code, n_years=5)
    if not series:
        return None, None
    p = series[-1]
    return p["value"], p["year"]


def _wb_multi_country(wb_code):
    """
    Fetch the latest value of one WB indicator for all 10 dashboard countries
    in a single API request.
    Returns {country_code: {"value": float, "year": int, "name": str}}
    """
    cache_key = f"drill_comp_v1_{wb_code}"
    cached = get_cached(cache_key)
    if cached is not None:
        return cached

    codes_str = ";".join(DASH_COUNTRY_CODES)
    url = (
        f"{WORLD_BANK_BASE_URL}/country/{codes_str}/indicator/{wb_code}"
        f"?format=json&date={DATA_END_YEAR - 4}:{DATA_END_YEAR}&per_page=200"
    )
    try:
        resp = requests.get(url, timeout=20)
        resp.raise_for_status()
        payload = resp.json()
    except Exception as exc:
        print(f"[Drilldown] WB multi-country fetch failed ({wb_code}): {exc}")
        return {}

    if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
        return {}

    # Keep most-recent non-null value per country (WB returns newest first)
    by_country = {}
    for entry in payload[1]:
        code2   = entry.get("country", {}).get("id", "")
        raw_val = entry.get("value")
        raw_dt  = entry.get("date")
        if code2 and raw_val is not None:
            try:
                year = int(raw_dt)
                val  = round(float(raw_val), 2)
                if code2 not in by_country or year > by_country[code2]["year"]:
                    by_country[code2] = {
                        "value": val,
                        "year":  year,
                        "name":  COUNTRIES.get(code2, {}).get("name", code2),
                    }
            except (ValueError, TypeError):
                pass

    set_cached(cache_key, by_country)
    return by_country


# ── Breakdown builder ─────────────────────────────────────────────────────────

def _build_breakdown(country_code, bdef):
    btype = bdef["type"]
    country_name = COUNTRIES.get(country_code, {}).get("name", country_code)

    if btype == "composition":
        components_data = []
        for comp in bdef["components"]:
            val, year = _wb_latest(country_code, comp["wb_code"])
            components_data.append({"label": comp["label"], "value": val, "year": year})

        # Compute "Other" as the remainder when components should sum to 100
        if bdef.get("has_other"):
            known = [c["value"] for c in components_data if c["value"] is not None]
            if known:
                remainder = round(100.0 - sum(known), 1)
                if remainder > 0:
                    components_data.append({"label": "Other", "value": remainder, "year": None})

        has_data = any(c["value"] is not None for c in components_data)
        return {
            "type":       "composition",
            "chart":      bdef.get("chart", "bar"),
            "unit":       bdef.get("unit", ""),
            "components": components_data,
            "note":       bdef.get("note"),
            "available":  has_data,
            "unavailable_msg": f"Breakdown data unavailable for {country_name}" if not has_data else None,
        }

    if btype == "contextual":
        stats_data = []
        for stat in bdef["stats"]:
            val, year = _wb_latest(country_code, stat["wb_code"])
            stats_data.append({
                "label": stat["label"],
                "value": val,
                "year":  year,
                "unit":  stat.get("unit", ""),
            })
        return {
            "type":  "contextual",
            "stats": stats_data,
            "note":  bdef.get("note"),
        }

    return {"type": "unavailable", "message": "No breakdown defined."}


# ── Comparison builder ────────────────────────────────────────────────────────

def _build_comparison(indicator_id):
    """Return [{country, name, value, year}, ...] for all 10 dashboard countries."""

    if indicator_id == "trade_openness":
        cache_key = "drill_comp_v1_trade_openness"
        cached = get_cached(cache_key)
        if cached is not None:
            return cached
        result = []
        for cc in DASH_COUNTRY_CODES:
            exp = _wb_series(cc, "NE.EXP.GNFS.ZS", n_years=3)
            imp = _wb_series(cc, "NE.IMP.GNFS.ZS", n_years=3)
            exp_m = {p["year"]: p["value"] for p in exp}
            imp_m = {p["year"]: p["value"] for p in imp}
            common = sorted(set(exp_m) & set(imp_m))
            if common:
                y = common[-1]
                result.append({
                    "country": cc,
                    "name":    COUNTRIES.get(cc, {}).get("name", cc),
                    "value":   round(exp_m[y] + imp_m[y], 2),
                    "year":    y,
                })
            else:
                result.append({"country": cc, "name": COUNTRIES.get(cc, {}).get("name", cc),
                                "value": None, "year": None})
        set_cached(cache_key, result)
        return result

    if indicator_id == "interest_rate":
        cache_key = "drill_comp_v1_interest_rate"
        cached = get_cached(cache_key)
        if cached is not None:
            return cached
        result = []
        for cc in DASH_COUNTRY_CODES:
            fred_id = FRED_CENTRAL_BANK_SERIES.get(cc)
            series  = _fetch_fred_series(cc, fred_id, n_years=3) if fred_id else []
            if not series:
                series = _wb_series(cc, "FR.INR.LEND", n_years=3)
            if series:
                p = series[-1]
                result.append({"country": cc, "name": COUNTRIES.get(cc, {}).get("name", cc),
                                "value": p["value"], "year": p["year"]})
            else:
                result.append({"country": cc, "name": COUNTRIES.get(cc, {}).get("name", cc),
                                "value": None, "year": None})
        set_cached(cache_key, result)
        return result

    # Standard WB multi-country fetch
    wb_code = _TREND_WB.get(indicator_id)
    if not wb_code:
        return []

    by_country = _wb_multi_country(wb_code)
    return [
        {
            "country": cc,
            "name":    COUNTRIES.get(cc, {}).get("name", cc),
            "value":   by_country.get(cc, {}).get("value"),
            "year":    by_country.get(cc, {}).get("year"),
        }
        for cc in DASH_COUNTRY_CODES
    ]


# ── Main public function ──────────────────────────────────────────────────────

def fetch_drilldown_data(country_code, indicator_id):
    """
    Return the full drill-down payload for one country + indicator.

    Shape:
    {
      "indicator_id":   "unemployment",
      "indicator_name": "Unemployment Rate",
      "country":        "GB",
      "unit":           "%",
      "trend":          [{year, value}, ...],     # up to 30 years
      "annotations":    [{year, label}, ...],
      "breakdown":      {type, chart?, components?, stats?, note?, available?},
      "comparison":     [{country, name, value, year}, ...]
    }
    """
    cache_key = f"drilldown_v1_{country_code}_{indicator_id}"
    cached = get_cached(cache_key)
    if cached is not None:
        return cached

    # Locate indicator metadata
    ind_meta = next((i for i in DASHBOARD_INDICATORS if i["id"] == indicator_id), None)
    if ind_meta is None:
        return {"error": f"Unknown indicator: {indicator_id}"}

    # ── 30-year trend ──────────────────────────────────────────────────────
    if indicator_id == "interest_rate":
        fred_id = FRED_CENTRAL_BANK_SERIES.get(country_code)
        trend   = _fetch_fred_series(country_code, fred_id, n_years=TREND_YEARS) if fred_id else []
        if not trend:
            trend = _wb_series(country_code, "FR.INR.LEND", TREND_YEARS)

    elif indicator_id == "trade_openness":
        exp   = _wb_series(country_code, "NE.EXP.GNFS.ZS", TREND_YEARS)
        imp   = _wb_series(country_code, "NE.IMP.GNFS.ZS",  TREND_YEARS)
        exp_m = {p["year"]: p["value"] for p in exp}
        imp_m = {p["year"]: p["value"] for p in imp}
        common = sorted(set(exp_m) & set(imp_m))
        trend  = [{"year": y, "value": round(exp_m[y] + imp_m[y], 2)} for y in common]

    else:
        wb_code = _TREND_WB.get(indicator_id)
        # Gini has large data gaps — fetch extra years to get more points
        n = TREND_YEARS + 10 if indicator_id == "gini" else TREND_YEARS
        trend = _wb_series(country_code, wb_code, n) if wb_code else []

    # Annotations filtered to the actual trend window
    trend_start = DATA_END_YEAR - TREND_YEARS
    annotations = [a for a in GLOBAL_ANNOTATIONS
                   if trend_start <= a["year"] <= DATA_END_YEAR]

    # ── Breakdown ──────────────────────────────────────────────────────────
    bdef = BREAKDOWN_DEFS.get(indicator_id)
    breakdown = _build_breakdown(country_code, bdef) if bdef else {
        "type":    "unavailable",
        "message": f"No breakdown defined for {ind_meta['name']}.",
    }

    # ── Comparison (all 10 countries) ──────────────────────────────────────
    comparison = _build_comparison(indicator_id)

    result = {
        "indicator_id":   indicator_id,
        "indicator_name": ind_meta["name"],
        "country":        country_code,
        "unit":           ind_meta.get("unit", ""),
        "trend":          trend,
        "annotations":    annotations,
        "breakdown":      breakdown,
        "comparison":     comparison,
    }

    set_cached(cache_key, result)
    return result
