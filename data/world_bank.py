"""
data/world_bank.py
------------------
Client for the World Bank Indicators API.

No API key required. Docs:
  https://datahelpdesk.worldbank.org/knowledgebase/articles/889392

URL pattern:
  GET https://api.worldbank.org/v2/country/{iso_codes}/indicator/{code}
      ?format=json&date={start}:{end}&per_page=1000
"""

import requests

from data.cache_manager import get_cached, set_cached
from data.indicators    import COUNTRIES
from config             import WORLD_BANK_BASE_URL, DATA_END_YEAR


def fetch_world_bank_data(
    country_codes: list,
    wb_code:       str,
    view:          str = "snapshot",
    years:         int = 10,
) -> dict:
    """
    Fetch indicator data for one or more countries from the World Bank API.

    Parameters
    ----------
    country_codes : list[str]
        ISO alpha-2 codes, e.g. ['US', 'GB', 'DE']
    wb_code : str
        World Bank indicator code, e.g. 'NY.GDP.PCAP.PP.CD'
    view : str
        'snapshot' → only the most recent available value per country
        'trend'    → annual values for the requested number of years
    years : int
        For trend view: how many years of history to fetch (10/20/30/40).
        Ignored for snapshot view.

    Returns
    -------
    dict  Keyed by country code:
        {
          "US": {
            "name":           "United States",
            "data":           [{"year": 2015, "value": 56000.0}, ...],
            "latest_value":   68000.0,
            "latest_year":    2023,
            "earliest_year":  2015,   ← first year with actual data
          },
          ...
        }
    """
    valid_codes = [c for c in country_codes if c in COUNTRIES]
    if not valid_codes:
        return {}

    # ---- Compute the date range ----
    end_year = DATA_END_YEAR
    if view == "snapshot":
        # For snapshot we fetch a short window (last 5 years) to find the
        # most recent non-null value without a large API payload.
        start_year = end_year - 4
    else:
        # For trend: N years ending at end_year
        # e.g. years=10, end_year=2024 → start=2015 (10 data points: 2015-2024)
        start_year = end_year - years + 1

    cache_key = f"wb_{wb_code}_{'_'.join(sorted(valid_codes))}_{view}_{years}"

    cached = get_cached(cache_key)
    if cached is not None:
        return cached

    raw_records = _fetch_all_pages(valid_codes, wb_code, start_year, end_year)
    result      = _process_records(raw_records, valid_codes, view)

    set_cached(cache_key, result)
    return result


def _fetch_all_pages(
    country_codes: list,
    wb_code:       str,
    start_year:    int,
    end_year:      int,
) -> list:
    """Make paginated requests to the World Bank API; return all records."""
    countries_str = ";".join(country_codes)
    date_range    = f"{start_year}:{end_year}"

    base_url = (
        f"{WORLD_BANK_BASE_URL}/country/{countries_str}"
        f"/indicator/{wb_code}"
        f"?format=json&date={date_range}&per_page=1000"
    )

    all_records = []
    page        = 1

    while True:
        try:
            response = requests.get(f"{base_url}&page={page}", timeout=20)
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as e:
            print(f"[World Bank] Request failed for {wb_code}: {e}")
            break
        except ValueError as e:
            print(f"[World Bank] JSON parse error for {wb_code}: {e}")
            break

        if not isinstance(data, list) or len(data) < 2 or not data[1]:
            break

        metadata    = data[0]
        records     = data[1]
        all_records.extend(records)

        total_pages = metadata.get("pages", 1)
        if page >= total_pages:
            break
        page += 1

    return all_records


def _process_records(records: list, requested_codes: list, view: str) -> dict:
    """Group and sort records; extract latest and earliest years."""
    result = {
        code: {
            "name":          COUNTRIES[code]["name"],
            "data":          [],
            "latest_value":  None,
            "latest_year":   None,
            "earliest_year": None,
        }
        for code in requested_codes
    }

    for record in records:
        country_id = record.get("country", {}).get("id")
        if country_id not in result:
            continue

        year_str = record.get("date")
        value    = record.get("value")

        if year_str is None or value is None:
            continue

        try:
            year = int(year_str)
        except ValueError:
            continue

        result[country_id]["data"].append({"year": year, "value": value})

    for code in result:
        entry = result[code]
        entry["data"].sort(key=lambda x: x["year"])

        if entry["data"]:
            entry["latest_value"]  = entry["data"][-1]["value"]
            entry["latest_year"]   = entry["data"][-1]["year"]
            entry["earliest_year"] = entry["data"][0]["year"]

        if view == "snapshot" and entry["data"]:
            entry["data"] = [entry["data"][-1]]

    return result
