"""
data/fred.py
------------
Client for the FRED (Federal Reserve Bank of St. Louis) API.

FRED is primarily a US-focused database but includes some international
series, mostly sourced from the OECD. It requires a free API key.

Get your key at: https://fred.stlouisfed.org/docs/api/api_key.html
Then add it to your .env file as: FRED_API_KEY=your_key_here

Note: For most cross-country comparisons in PolitEconomics, the World Bank
is the primary source. FRED is currently a placeholder for future indicators
such as central bank interest rates and exchange rates where FRED has the
best or most timely data.

FRED API endpoint:
  GET https://api.stlouisfed.org/fred/series/observations
      ?series_id=FEDFUNDS&api_key=...&file_type=json
"""

import requests

from data.cache_manager import get_cached, set_cached
from data.indicators    import COUNTRIES
from config             import FRED_BASE_URL, FRED_API_KEY, DATA_START_YEAR, DATA_END_YEAR


def fetch_fred_data(country_codes: list, indicator_meta: dict, view: str = "snapshot") -> dict:
    """
    Fetch data from FRED for the given countries.

    FRED indicators in indicators.py use a 'source_code' that is a series
    ID string, e.g. 'FEDFUNDS'. For multi-country indicators the code may
    contain a '{cc}' placeholder replaced with a country identifier.

    Parameters
    ----------
    country_codes : list[str]
        ISO alpha-2 codes, e.g. ['US', 'GB']
    indicator_meta : dict
        Full indicator dict from indicators.py
    view : str
        'snapshot' or 'trend'

    Returns
    -------
    dict  Same format as world_bank.fetch_world_bank_data output.
          Returns empty dict if no API key is configured.
    """
    if not FRED_API_KEY:
        # Can't fetch without an API key; return empty so the app still works
        print("[FRED] No API key configured — skipping FRED data fetch.")
        print("[FRED] Add FRED_API_KEY to your .env file to enable FRED indicators.")
        return {}

    series_code = indicator_meta.get("source_code", "")
    result      = {}

    for code in country_codes:
        # Replace {cc} placeholder with the country identifier if present
        series_id = series_code.replace("{cc}", code)
        cache_key = f"fred_{series_id}_{view}"

        # Try cache first
        cached = get_cached(cache_key)
        if cached is not None:
            result[code] = cached
            continue

        # Fetch from FRED
        country_data = _fetch_series(series_id, code)
        if country_data:
            if view == "snapshot" and country_data["data"]:
                country_data["data"] = [country_data["data"][-1]]
            result[code] = country_data
            set_cached(cache_key, country_data)

    return result


def _fetch_series(series_id: str, country_code: str) -> dict | None:
    """
    Fetch all observations for a single FRED series and return them
    in our standard country-data format.

    Returns None if the request fails or the series has no data.
    """
    url    = f"{FRED_BASE_URL}/series/observations"
    params = {
        "series_id":          series_id,
        "api_key":            FRED_API_KEY,
        "file_type":          "json",
        "observation_start":  f"{DATA_START_YEAR}-01-01",
        "observation_end":    f"{DATA_END_YEAR}-12-31",
        "frequency":          "a",            # Aggregate to annual
        "aggregation_method": "avg",          # Use the annual average
    }

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        print(f"[FRED] Request failed for series {series_id}: {e}")
        return None
    except ValueError:
        print(f"[FRED] JSON parse error for series {series_id}")
        return None

    observations = data.get("observations", [])
    parsed_data  = []

    for obs in observations:
        value_str = obs.get("value", ".")
        if value_str == ".":
            continue   # FRED uses "." to denote missing values
        try:
            year  = int(obs["date"][:4])   # "YYYY-MM-DD" → year int
            value = float(value_str)
            parsed_data.append({"year": year, "value": value})
        except (ValueError, KeyError):
            continue

    if not parsed_data:
        return None

    parsed_data.sort(key=lambda x: x["year"])
    latest = parsed_data[-1]

    return {
        "name":         COUNTRIES.get(country_code, {}).get("name", country_code),
        "data":         parsed_data,
        "latest_value": latest["value"],
        "latest_year":  latest["year"],
    }
