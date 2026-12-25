"""Client for NASA's NeoWs (Near Earth Object Web Service) REST API."""

from __future__ import annotations

import json
import logging
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import requests

from .config import (
    CACHE_FILENAME,
    DATA_DIR,
    DEFAULT_API_KEY,
    MAX_API_DAYS,
    NASA_NEOWS_FEED_URL,
)

logger = logging.getLogger(__name__)


class NeoFetchError(RuntimeError):
    """Raised when NASA NEO data cannot be retrieved from API or cache."""


def fetch_neo_feed(
    start_date: date | None = None,
    end_date: date | None = None,
    api_key: str | None = None,
    cache_path: Path | None = None,
    offline: bool = False,
    timeout: int = 20,
) -> tuple[dict[str, Any], str]:
    """Fetch Near-Earth Object feed data from NASA NeoWs with cache fallback.

    Returns:
        Tuple of ``(payload_dict, source_label)`` where ``source_label`` is
        ``"live_api"`` or ``"cached_file"``.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    target_cache = cache_path or (DATA_DIR / CACHE_FILENAME)

    if offline:
        return _load_cache(target_cache), "cached_file"

    start = start_date or date.today()
    end = end_date or (start + timedelta(days=MAX_API_DAYS - 1))
    span_days = (end - start).days + 1
    if span_days < 1 or span_days > MAX_API_DAYS:
        raise ValueError(
            f"NASA NeoWs feed supports 1 to {MAX_API_DAYS} days per request (got {span_days})."
        )

    params = {
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "api_key": api_key or DEFAULT_API_KEY,
    }

    try:
        response = requests.get(NASA_NEOWS_FEED_URL, params=params, timeout=timeout)
        response.raise_for_status()
        payload = response.json()
        if "near_earth_objects" not in payload:
            raise NeoFetchError(
                "Unexpected NASA API response: missing 'near_earth_objects' field."
            )
        target_cache.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        logger.info("Fetched live NEO data (%s to %s) and cached to %s", start, end, target_cache)
        return payload, "live_api"
    except (requests.RequestException, ValueError, NeoFetchError) as exc:
        logger.warning("Live NASA API fetch failed (%s). Checking local cache...", exc)
        if target_cache.exists():
            return _load_cache(target_cache), "cached_file"
        raise NeoFetchError(
            f"Could not fetch live NASA NEO data ({exc}) and no cache exists at {target_cache}."
        ) from exc


def _load_cache(cache_path: Path) -> dict[str, Any]:
    if not cache_path.exists():
        raise NeoFetchError(f"Offline mode requested, but cache file not found: {cache_path}")
    payload = json.loads(cache_path.read_text(encoding="utf-8"))
    if "near_earth_objects" not in payload:
        raise NeoFetchError(f"Cached file {cache_path} is missing 'near_earth_objects'.")
    return payload
