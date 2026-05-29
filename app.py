"""
app.py
------
Main Flask application for PolitEconomics.

This file:
  1. Creates the Flask web server
  2. Defines all API endpoints that the browser calls
  3. Routes data requests to the correct data-fetching module
  4. Serves the main HTML page

To run locally:
    python app.py

Then open http://localhost:5000 in your browser.

Flask documentation: https://flask.palletsprojects.com/
"""

from flask import Flask, jsonify, request, render_template

from data.indicators import (
    get_all_indicators,
    get_indicator_by_id,
    COUNTRIES,
    COUNTRY_GROUPS,
)
from data.world_bank import fetch_world_bank_data
from data.fred       import fetch_fred_data
from data.oecd       import fetch_oecd_data
from data.dashboard  import fetch_dashboard_data
from data.drilldown  import fetch_drilldown_data
from config          import MAX_COUNTRIES


# ---------------------------------------------------------------------------
# Create the Flask app
# Flask automatically looks for templates in the /templates folder
# and static files (CSS, JS) in the /static folder.
# ---------------------------------------------------------------------------
app = Flask(__name__)


# ===========================================================================
# Page Routes — serve HTML
# ===========================================================================

@app.route("/")
def index():
    """Serve the main application page (templates/index.html)."""
    return render_template("index.html")


# ===========================================================================
# API Routes — return JSON data to the browser's JavaScript
# ===========================================================================

@app.route("/api/countries")
def api_countries():
    """
    Return the full list of countries and group presets.

    The frontend uses this to populate the country selector on page load.

    Response example:
    {
      "countries": {
        "US": {"name": "United States", "region": "North America"},
        ...
      },
      "groups": {
        "G20": {"name": "G20 Nations", "codes": ["US", "GB", ...], ...},
        ...
      }
    }
    """
    return jsonify({"countries": COUNTRIES, "groups": COUNTRY_GROUPS})


@app.route("/api/indicators")
def api_indicators():
    """
    Return all indicator categories and indicators.

    The frontend uses this to populate the Category and Indicator dropdowns.

    Response example:
    {
      "categories": [
        {"id": "purchasing_power", "name": "Purchasing Power & Real Wages"},
        ...
      ],
      "indicators": [
        {
          "id": "gdp_per_capita_ppp",
          "name": "GDP per Capita (PPP-adjusted)",
          "category": "purchasing_power",
          "unit": "Intl. $",
          ...
        },
        ...
      ]
    }
    """
    return jsonify(get_all_indicators())


@app.route("/api/data")
def api_data():
    """
    Fetch economic data for a given set of countries and indicator.

    Query parameters:
        countries   Comma-separated ISO alpha-2 codes, e.g. "US,GB,DE"
        indicator   Indicator ID string, e.g. "gdp_per_capita_ppp"
        view        "snapshot" (latest value only) or "trend" (10-year history)

    Example request:
        GET /api/data?countries=US,GB,DE&indicator=gdp_per_capita_ppp&view=trend

    Example response:
    {
      "indicator": {
        "id": "gdp_per_capita_ppp",
        "name": "GDP per Capita (PPP-adjusted)",
        "unit": "Intl. $",
        "format": "currency",
        "explainer": "...",
        ...
      },
      "view": "trend",
      "data": {
        "US": {
          "name": "United States",
          "data": [
            {"year": 2013, "value": 52000.0},
            {"year": 2014, "value": 54000.0},
            ...
          ],
          "latest_value": 68000.0,
          "latest_year": 2023
        },
        "GB": { ... }
      }
    }
    """
    # --- Parse query parameters ---
    countries_param = request.args.get("countries", "").strip()
    indicator_id    = request.args.get("indicator",  "").strip()
    view            = request.args.get("view",       "snapshot").strip()

    # Basic validation — return helpful error messages
    if not countries_param:
        return jsonify({"error": "Missing required parameter: 'countries'"}), 400

    if not indicator_id:
        return jsonify({"error": "Missing required parameter: 'indicator'"}), 400

    if view not in ("snapshot", "trend"):
        return jsonify({"error": "Parameter 'view' must be 'snapshot' or 'trend'"}), 400

    # Parse years parameter — how many years of history for trend view
    # Allowed values: 10, 20, 30, 40
    try:
        years = int(request.args.get("years", "10"))
        if years not in (10, 20, 30, 40):
            years = 10
    except ValueError:
        years = 10

    # Parse the comma-separated country list and normalise to uppercase
    country_codes = [c.strip().upper() for c in countries_param.split(",") if c.strip()]

    # Cap at MAX_COUNTRIES to avoid overly large API requests
    if len(country_codes) > MAX_COUNTRIES:
        country_codes = country_codes[:MAX_COUNTRIES]

    # --- Look up the indicator definition ---
    indicator = get_indicator_by_id(indicator_id)
    if indicator is None:
        return jsonify({"error": f"Unknown indicator: '{indicator_id}'"}), 404

    # --- Fetch data from the appropriate external API ---
    source      = indicator.get("source")
    source_code = indicator.get("source_code")

    if source == "world_bank":
        data = fetch_world_bank_data(country_codes, source_code, view, years)

    elif source == "fred":
        data = fetch_fred_data(country_codes, indicator, view)

    elif source == "oecd":
        data = fetch_oecd_data(country_codes, indicator, view)

    else:
        return jsonify({"error": f"Unrecognised data source: '{source}'"}), 500

    # --- Return the structured response ---
    return jsonify({
        "indicator": indicator,
        "view":      view,
        "data":      data,
    })


@app.route("/api/dashboard")
def api_dashboard():
    """
    Return a full single-country dashboard payload.

    Query parameters:
        country   ISO alpha-2 code, e.g. "GB"

    Response shape:
    {
      "country":      "GB",
      "country_name": "United Kingdom",
      "tier1":        [ { id, name, value, year, unit, status, change,
                          trend_good, sparkline, ... }, ... ],
      "tier2":        [ { id, name, value, year, unit, status,
                          gauge_max, ... }, ... ]
    }
    """
    country = request.args.get("country", "GB").strip().upper()

    if country not in COUNTRIES:
        return jsonify({"error": f"Unknown country code: '{country}'"}), 404

    data = fetch_dashboard_data(country)
    return jsonify(data)


@app.route("/api/drilldown")
def api_drilldown():
    """
    Return drill-down data for one country + indicator.

    Query parameters:
        country    ISO alpha-2 code, e.g. "GB"
        indicator  Indicator ID, e.g. "unemployment"

    Response shape:
    {
      "indicator_id":   "unemployment",
      "indicator_name": "Unemployment Rate",
      "country":        "GB",
      "unit":           "%",
      "trend":          [{year, value}, ...],
      "annotations":    [{year, label}, ...],
      "breakdown":      {...},
      "comparison":     [{country, name, value, year}, ...]
    }
    """
    country      = request.args.get("country",   "GB").strip().upper()
    indicator_id = request.args.get("indicator", "").strip()

    if country not in COUNTRIES:
        return jsonify({"error": f"Unknown country code: '{country}'"}), 404
    if not indicator_id:
        return jsonify({"error": "Missing required parameter: 'indicator'"}), 400

    data = fetch_drilldown_data(country, indicator_id)
    if "error" in data:
        return jsonify(data), 404
    return jsonify(data)


@app.route("/api/cache/clear", methods=["POST"])
def api_clear_cache():
    """
    Delete all cached API response files.

    Use this if you want to force fresh data from the APIs.
    POST /api/cache/clear
    """
    from data.cache_manager import clear_cache
    clear_cache()
    return jsonify({"message": "Cache cleared. Next data request will re-fetch from APIs."})


# ===========================================================================
# Entry point
# ===========================================================================
if __name__ == "__main__":
    print("=" * 60)
    print("  PolitEconomics — starting local server")
    print("  Open http://localhost:5000 in your browser")
    print("=" * 60)
    # debug=True enables auto-reload when you save changes to any .py file
    app.run(debug=True, port=5000)
