"""
data/cache_manager.py
---------------------
Simple file-based caching for API responses.

When we fetch data from an external API, we save the result as a JSON file
in the /cache directory. Next time the same data is requested, we check if
a recent cached version exists and use it instead of making a new API call.

This keeps the app fast and avoids hitting API rate limits. The cache
automatically expires after CACHE_TTL_HOURS (set in config.py).

Usage:
    from data.cache_manager import get_cached, set_cached

    cached = get_cached("my_cache_key")
    if cached is not None:
        return cached          # Use the cache

    fresh_data = fetch_from_api(...)
    set_cached("my_cache_key", fresh_data)   # Save for next time
    return fresh_data
"""

import os
import json
import hashlib
import time

from config import CACHE_DIR, CACHE_TTL_HOURS


def _get_cache_path(cache_key: str) -> str:
    """
    Convert a cache key string into a file path inside CACHE_DIR.

    We MD5-hash the key so filenames are short and filesystem-safe,
    regardless of how long or complex the cache key is.
    """
    key_hash = hashlib.md5(cache_key.encode()).hexdigest()
    return os.path.join(CACHE_DIR, f"{key_hash}.json")


def get_cached(cache_key: str):
    """
    Try to load cached data for a given key.

    Returns the data (as a Python dict or list) if:
      - A cache file exists for this key, AND
      - The file is younger than CACHE_TTL_HOURS

    Returns None if no valid cache is found.
    """
    cache_path = _get_cache_path(cache_key)

    # No file → cache miss
    if not os.path.exists(cache_path):
        return None

    # File exists but is stale → cache miss
    file_age_seconds = time.time() - os.path.getmtime(cache_path)
    max_age_seconds  = CACHE_TTL_HOURS * 3600
    if file_age_seconds > max_age_seconds:
        return None

    # Load and return the cached data
    try:
        with open(cache_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        # Corrupt or unreadable file → treat as a miss
        return None


def set_cached(cache_key: str, data) -> None:
    """
    Save data to the cache under the given key.

    `data` should be a Python dict or list that can be serialised to JSON.
    Silently does nothing if the write fails (e.g. disk full).
    """
    os.makedirs(CACHE_DIR, exist_ok=True)  # Create /cache folder if missing
    cache_path = _get_cache_path(cache_key)

    try:
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except IOError as e:
        print(f"[Cache] Warning: could not write cache file: {e}")


def clear_cache() -> None:
    """Delete all .json files in CACHE_DIR. Useful for forcing a data refresh."""
    if not os.path.exists(CACHE_DIR):
        return

    count = 0
    for filename in os.listdir(CACHE_DIR):
        if filename.endswith(".json"):
            os.remove(os.path.join(CACHE_DIR, filename))
            count += 1

    print(f"[Cache] Cleared {count} cached file(s).")
