"""
config.py
---------
Central configuration for PolitEconomics.

All API keys, base URLs, and app-wide settings live here.
To use API keys, copy .env.example to .env and fill in your keys.
The .env file is in .gitignore and should never be committed.
"""

import os
from dotenv import load_dotenv

# Load environment variables from a .env file if it exists
load_dotenv()

# ---------------------------------------------------------------------------
# API Keys
# ---------------------------------------------------------------------------

# FRED (Federal Reserve Bank of St. Louis) — get a free key at:
# https://fred.stlouisfed.org/docs/api/api_key.html
FRED_API_KEY = os.getenv("FRED_API_KEY", "")

# World Bank API is completely free and requires no key.
# OECD public SDMX API also requires no key.

# ---------------------------------------------------------------------------
# API Base URLs
# ---------------------------------------------------------------------------

WORLD_BANK_BASE_URL = "https://api.worldbank.org/v2"
FRED_BASE_URL       = "https://api.stlouisfed.org/fred"
OECD_BASE_URL       = "https://sdmx.oecd.org/public/rest/data"

# ---------------------------------------------------------------------------
# Cache Settings
# ---------------------------------------------------------------------------

# Path to the folder that stores cached API responses
CACHE_DIR = os.path.join(os.path.dirname(__file__), "cache")

# How many hours a cached file is considered fresh before we re-fetch
CACHE_TTL_HOURS = 24

# ---------------------------------------------------------------------------
# Data Range Settings
# ---------------------------------------------------------------------------

# Year range fetched for trend charts (~10 years)
DATA_START_YEAR = 2013
DATA_END_YEAR   = 2024

# Maximum number of countries allowed in a single API request
MAX_COUNTRIES = 20
