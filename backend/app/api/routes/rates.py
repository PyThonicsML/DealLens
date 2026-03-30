"""
Market Rates endpoint — fetches latest rates from FRED API with 24-hour cache.
"""

import asyncio
import logging
import time
from typing import Dict, Any, Optional

import httpx
from fastapi import APIRouter

from app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/rates", tags=["rates"])

FRED_BASE = "https://api.stlouisfed.org/fred/series/observations"

SERIES = [
    {"series_id": "DGS10", "name": "10yr Treasury"},
    {"series_id": "MORTGAGE30US", "name": "30yr Fixed"},
    {"series_id": "DPRIME", "name": "Prime Rate"},
    {"series_id": "SOFR", "name": "SOFR"},
]

# In-memory cache: {series_id: {"value": float, "date": str, "fetched_at": float}}
_cache: Dict[str, Dict[str, Any]] = {}
CACHE_TTL = 24 * 60 * 60  # 24 hours in seconds


async def _fetch_series(client: httpx.AsyncClient, series_id: str, api_key: str) -> Optional[Dict[str, Any]]:
    """Fetch the latest observation for a FRED series."""
    try:
        resp = await client.get(FRED_BASE, params={
            "series_id": series_id,
            "api_key": api_key,
            "file_type": "json",
            "sort_order": "desc",
            "limit": 1,
        }, timeout=10.0)
        resp.raise_for_status()
        data = resp.json()
        obs = data.get("observations", [])
        if obs and obs[0].get("value") != ".":
            return {
                "value": float(obs[0]["value"]),
                "date": obs[0]["date"],
                "fetched_at": time.time(),
            }
    except Exception as e:
        logger.warning(f"FRED fetch failed for {series_id}: {e}")
    return None


@router.get("")
async def get_market_rates():
    """Return latest market rates, using 24-hour cache."""
    api_key = settings.FRED_API_KEY
    now = time.time()
    results = []

    # Check if all cached values are fresh
    all_fresh = all(
        s["series_id"] in _cache and (now - _cache[s["series_id"]]["fetched_at"]) < CACHE_TTL
        for s in SERIES
    )

    if not all_fresh and api_key:
        # Fetch stale/missing series in parallel
        async with httpx.AsyncClient() as client:
            tasks = []
            for s in SERIES:
                cached = _cache.get(s["series_id"])
                if cached and (now - cached["fetched_at"]) < CACHE_TTL:
                    continue
                tasks.append((s["series_id"], _fetch_series(client, s["series_id"], api_key)))

            if tasks:
                fetched = await asyncio.gather(*[t[1] for t in tasks], return_exceptions=True)
                for i, (series_id, _) in enumerate(tasks):
                    result = fetched[i]
                    if isinstance(result, dict) and result is not None:
                        _cache[series_id] = result

    # Build response from cache
    latest_date = None
    for s in SERIES:
        cached = _cache.get(s["series_id"])
        if cached:
            results.append({
                "name": s["name"],
                "series": s["series_id"],
                "value": cached["value"],
                "date": cached["date"],
            })
            if latest_date is None or cached["date"] > latest_date:
                latest_date = cached["date"]
        else:
            results.append({
                "name": s["name"],
                "series": s["series_id"],
                "value": None,
                "date": None,
            })

    return {
        "rates": results,
        "updated_at": latest_date,
    }
