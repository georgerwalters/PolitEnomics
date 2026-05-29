"""
data/oecd.py
------------
Client for the OECD SDMX-JSON API.

The OECD covers 38 member countries with detailed data on tax, labour,
education, health, and more. The public API is free with no key required.

OECD API base URL:
  https://sdmx.oecd.org/public/rest/data/{dataset}/{filter}

The SDMX-JSON format is more complex than the World Bank API.
Dimensions (country, time, etc.) are stored as separate index arrays
and observations are referenced by position indices — we parse those here.

OECD indicators in indicators.py use source_code as a dict:
    {
        "dataset":         "MIN2AVE",
        "filter_template": "AUS+GBR+USA.MW_INCL_SUPPLEMENTS.A"
    }
The {cc} placeholder in filter_template is replaced with the joined
OECD 3-letter country codes for the requested countries.

Documentation: https://data.oecd.org/api/sdmx-json-documentation/
"""

import requests

from data.cache_manager import get_cached, set_cached
from data.indicators    import COUNTRIES
from config             import OECD_BASE_URL, DATA_START_YEAR, DATA_END_YEAR


# Map our ISO alpha-2 codes to the 3-letter codes OECD uses in its API
OECD_COUNTRY_MAP = {
    "AU": "AUS", "AT": "AUT", "BE": "BEL", "CA": "CAN", "CL": "CHL",
    "CO": "COL", "CZ": "CZE", "DK": "DNK", "EE": "EST", "FI": "FIN",
    "FR": "FRA", "DE": "DEU", "GR": "GRC", "HU": "HUN", "IE": "IRL",
    "IL": "ISR", "IT": "ITA", "JP": "JPN", "KR": "KOR", "LV": "LVA",
    "LT": "LTU", "LU": "LUX", "MX": "MEX", "NL": "NLD", "NZ": "NZL",
    "NO": "NOR", "PL": "POL", "PT": "PRT", "SK": "SVK", "SI": "SVN",
    "ES": "ESP", "SE": "SWE", "CH": "CHE", "TR": "TUR", "GB": "GBR",
    "US": "USA",
    # Non-OECD members sometimes included in OECD datasets:
    "BR": "BRA", "CN": "CHN", "IN": "IND", "ID": "IDN", "RU": "RUS",
    "SA": "SAU", "ZA": "ZAF", "AR": "ARG",
}


def fetch_oecd_data(country_codes: list, indicator_meta: dict, view: str = "snapshot") -> dict:
    """
    Fetch data from the OECD SDMX API.

    Parameters
    ----------
    country_codes : list[str]
        ISO alpha-2 codes, e.g. ['US', 'GB', 'DE']
    indicator_meta : dict
        Full indicator dict from indicators.py; source_code must be a dict
        with 'dataset' and 'filter_template' keys.
    view : str
        'snapshot' or 'trend'

    Returns
    -------
    dict  Same structure as world_bank.fetch_world_bank_data output.
          Returns empty dict if source_code format is unexpected.
    """
    source_code = indicator_meta.get("source_code")

    # OECD indicators use a dict source_code; World Bank uses a string.
    # If it's a string, this function was called incorrectly.
    if not isinstance(source_code, dict):
        return {}

    dataset         = source_code.get("dataset")
    filter_template = source_code.get("filter_template")

    if not dataset or not filter_template:
        return {}

    # Map country codes to OECD format; skip unsupported countries
    oecd_codes = []
    reverse_map = {}   # OECD code → our alpha-2 code, for parsing the response

    for code in country_codes:
        oecd_code = OECD_COUNTRY_MAP.get(code)
        if oecd_code:
            oecd_codes.append(oecd_code)
            reverse_map[oecd_code] = code

    if not oecd_codes:
        return {}

    cache_key = f"oecd_{dataset}_{'_'.join(sorted(oecd_codes))}_{view}"
    cached    = get_cached(cache_key)
    if cached is not None:
        return cached

    # Replace the {cc} placeholder with plus-separated OECD codes
    countries_str = "+".join(oecd_codes)
    filter_str    = filter_template.replace("{cc}", countries_str)
    url           = f"{OECD_BASE_URL}/{dataset}/{filter_str}"

    params = {
        "startPeriod": str(DATA_START_YEAR),
        "endPeriod":   str(DATA_END_YEAR),
    }
    headers = {"Accept": "application/vnd.sdmx.data+json;version=1.0"}

    try:
        response = requests.get(url, params=params, headers=headers, timeout=25)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        print(f"[OECD] Request failed for dataset {dataset}: {e}")
        return {}
    except ValueError:
        print(f"[OECD] JSON parse error for dataset {dataset}")
        return {}

    result = _parse_sdmx_response(data, reverse_map, view)
    set_cached(cache_key, result)
    return result


def _parse_sdmx_response(data: dict, reverse_map: dict, view: str) -> dict:
    """
    Parse the SDMX-JSON response format into our standard structure.

    SDMX-JSON stores data compactly:
      - 'structure.dimensions.observation' → ordered list of dimension metadata
      - 'dataSets[0].observations' → dict mapping "d0:d1:d2:..." index strings
        to [value, ...] arrays

    We identify which dimension is time (TIME_PERIOD) and which is location
    (LOCATION / REF_AREA / COU) by their 'id' field, then decode each
    observation key accordingly.
    """
    result = {}

    try:
        structure    = data.get("data", {}).get("structure", {})
        datasets     = data.get("data", {}).get("dataSets", [])

        if not datasets:
            return {}

        observations = datasets[0].get("observations", {})
        dimensions   = structure.get("dimensions", {}).get("observation", [])

        # Find the position index of the time and location dimensions
        time_index     = None
        location_index = None

        for i, dim in enumerate(dimensions):
            dim_id = dim.get("id", "")
            if dim_id in ("TIME_PERIOD", "TIME"):
                time_index = i
            elif dim_id in ("LOCATION", "REF_AREA", "COU", "COUNTRY"):
                location_index = i

        if time_index is None or location_index is None:
            print("[OECD] Could not identify time/location dimensions in response.")
            return {}

        # Build lookup arrays: index → value string
        time_values     = [v["id"] for v in dimensions[time_index].get("values", [])]
        location_values = [v["id"] for v in dimensions[location_index].get("values", [])]

        # Decode each observation
        for key, obs_values in observations.items():
            indices = [int(x) for x in key.split(":")]

            if len(indices) <= max(time_index, location_index):
                continue

            time_val     = time_values[indices[time_index]]
            location_val = location_values[indices[location_index]]

            our_code = reverse_map.get(location_val)
            if not our_code:
                continue

            value = obs_values[0] if obs_values else None
            if value is None:
                continue

            try:
                year = int(time_val[:4])
            except (ValueError, IndexError):
                continue

            if our_code not in result:
                result[our_code] = {
                    "name":         COUNTRIES.get(our_code, {}).get("name", our_code),
                    "data":         [],
                    "latest_value": None,
                    "latest_year":  None,
                }

            result[our_code]["data"].append({"year": year, "value": value})

    except (KeyError, IndexError, TypeError) as e:
        print(f"[OECD] Error parsing SDMX response: {e}")
        return {}

    # Sort and finalise each country's entry
    for code in result:
        entry = result[code]
        entry["data"].sort(key=lambda x: x["year"])

        if entry["data"]:
            latest             = entry["data"][-1]
            entry["latest_value"] = latest["value"]
            entry["latest_year"]  = latest["year"]

        if view == "snapshot" and entry["data"]:
            entry["data"] = [entry["data"][-1]]

    return result
