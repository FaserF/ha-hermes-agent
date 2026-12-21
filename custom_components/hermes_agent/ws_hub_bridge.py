"""Async bridge from Hermes Agent HA WebSocket API to Jarvis Hub & TV Store."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

import aiohttp
from homeassistant.helpers import aiohttp_client
from homeassistant.helpers.storage import Store

from .const import CONF_HUB_FLEET_URL, DOMAIN, LOGGER

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

DEFAULT_HUB_URL = "https://jarvis.tailnet.fabiseitz.de"
TV_SETTINGS_STORAGE_KEY = f"{DOMAIN}.tv_screensaver_settings"
TV_SETTINGS_STORAGE_VERSION = 1
HUB_REQUEST_TIMEOUT = 8.0
TV_PAYLOAD_FRESH_TTL = 25.0
TV_PAYLOAD_STALE_TTL = 900.0
_TV_PAYLOAD_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_TV_REFRESH_TASKS: dict[str, asyncio.Task[Any]] = {}

DEFAULT_TV_SETTINGS: dict[str, Any] = {
    "interval_seconds": 60,
    "wallpaper_source": "all",
    "subreddits": "EarthPorn+SpacePorn+CityPorn+MinimalWallpaper",
    "custom_url": "",
    "dim_percent": 35,
    "ken_burns": True,
    "oled_shift": True,
    "show_weather": True,
    "show_smarthome": True,
    "show_agents": True,
    "show_media": True,
    "show_seconds": False,
    "energy_saver": True,
}

FALLBACK_WALLPAPERS: list[dict[str, str]] = [
    {
        "url": "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=1920&q=85",
        "title": "Yosemite Valley Mist at Sunrise",
        "source": "Unsplash 4K",
    },
    {
        "url": "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=1920&q=85",
        "title": "Alpine Peaks & Dramatic Clouds",
        "source": "Unsplash 4K",
    },
    {
        "url": "https://images.unsplash.com/photo-1511497584788-87676104235f?auto=format&fit=crop&w=1920&q=85",
        "title": "Pacific Northwest Forest Fog",
        "source": "Unsplash 4K",
    },
    {
        "url": "https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?auto=format&fit=crop&w=1920&q=85",
        "title": "Highland Valley Morning Glow",
        "source": "Unsplash 4K",
    },
    {
        "url": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1920&q=85",
        "title": "Tropical Sunset Horizon",
        "source": "Unsplash 4K",
    },
    {
        "url": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1920&q=85",
        "title": "Orbital Earth Night Lights from Space",
        "source": "NASA / Unsplash",
    },
    {
        "url": "https://images.unsplash.com/photo-1519681393784-d120267933ba?auto=format&fit=crop&w=1920&q=85",
        "title": "Starry Night Over Snow Mountains",
        "source": "Unsplash 4K",
    },
    {
        "url": "https://images.unsplash.com/photo-1477959858617-67f85cf4f1df?auto=format&fit=crop&w=1920&q=85",
        "title": "Metropolitan Skyline Twilight",
        "source": "Unsplash 4K",
    },
]

_BOOL_KEYS = frozenset(
    {
        "ken_burns",
        "oled_shift",
        "show_weather",
        "show_smarthome",
        "show_agents",
        "show_media",
        "show_seconds",
        "energy_saver",
    }
)
_STR_KEYS = frozenset({"wallpaper_source", "subreddits", "custom_url"})


def sanitize_tv_settings(raw: dict[str, Any] | None) -> dict[str, Any]:
    """Validate and merge TV screensaver settings with defaults."""
    merged = dict(DEFAULT_TV_SETTINGS)
    if not isinstance(raw, dict):
        return merged
    if "interval_seconds" in raw:
        try:
            merged["interval_seconds"] = max(15, min(900, int(raw["interval_seconds"])))
        except TypeError, ValueError:
            pass
    if "dim_percent" in raw:
        try:
            merged["dim_percent"] = max(10, min(85, int(raw["dim_percent"])))
        except TypeError, ValueError:
            pass
    for key in _BOOL_KEYS:
        if key in raw:
            merged[key] = bool(raw[key])
    for key in _STR_KEYS:
        if key in raw and raw[key] is not None:
            merged[key] = str(raw[key]).strip()[:500]
    return merged


def _get_tv_store(hass: HomeAssistant) -> Store[dict[str, Any]]:
    store_key = f"{DOMAIN}_tv_settings_store"
    if store_key not in hass.data:
        hass.data[store_key] = Store(
            hass, TV_SETTINGS_STORAGE_VERSION, TV_SETTINGS_STORAGE_KEY
        )
    return hass.data[store_key]


async def async_load_tv_settings(hass: HomeAssistant) -> dict[str, Any]:
    """Load persisted TV screensaver settings."""
    try:
        stored = await _get_tv_store(hass).async_load()
    except Exception as err:
        LOGGER.debug("Failed loading TV screensaver settings: %s", err)
        stored = None
    return sanitize_tv_settings(stored)


async def async_save_tv_settings(
    hass: HomeAssistant, updates: dict[str, Any]
) -> dict[str, Any]:
    """Merge, persist, and return TV screensaver settings."""
    current = await async_load_tv_settings(hass)
    merged = sanitize_tv_settings({**current, **updates})
    await _get_tv_store(hass).async_save(merged)
    return merged


def resolve_hub_url(hass: HomeAssistant) -> str:
    """Resolve configured Jarvis Hub base URL from config entries or default."""
    entries = getattr(hass, "config_entries", None)
    if entries is not None and hasattr(entries, "async_entries"):
        for entry in entries.async_entries(DOMAIN):
            candidate = (
                entry.options.get(CONF_HUB_FLEET_URL)
                or entry.data.get(CONF_HUB_FLEET_URL)
                or ""
            ).strip()
            if candidate.startswith(("http://", "https://")):
                return candidate.rstrip("/")
    return DEFAULT_HUB_URL


async def async_hub_request(
    hass: HomeAssistant,
    client: Any,
    method: str,
    path: str,
    *,
    params: dict[str, str] | None = None,
    payload: dict[str, Any] | None = None,
    timeout: float = HUB_REQUEST_TIMEOUT,
) -> dict[str, Any]:
    """Send an async JSON request to Jarvis Hub with graceful offline fallback."""
    base_url = resolve_hub_url(hass)
    url = f"{base_url}{path}"
    headers: dict[str, str] = {"Accept": "application/json"}
    api_key = getattr(client, "_api_key", None)
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    try:
        session = aiohttp_client.async_get_clientsession(hass)
        async with asyncio.timeout(timeout):
            async with session.request(
                method.upper(), url, headers=headers, params=params, json=payload
            ) as resp:
                if resp.status >= 400:
                    LOGGER.debug(
                        "Hub request %s %s returned HTTP %s", method, path, resp.status
                    )
                    return {
                        "ok": False,
                        "fallback": True,
                        "status": resp.status,
                        "error": f"HTTP {resp.status}",
                    }
                data = await resp.json(content_type=None)
                if isinstance(data, dict):
                    return data
                return {"ok": True, "data": data}
    except (TimeoutError, aiohttp.ClientError, ValueError) as err:
        LOGGER.debug("Hub request %s %s failed: %s", method, path, err)
        return {"ok": False, "fallback": True, "error": str(err)}


def _build_fallback_wallpapers(settings: dict[str, Any]) -> list[dict[str, str]]:
    pool: list[dict[str, str]] = []
    custom = settings.get("custom_url", "")
    if isinstance(custom, str) and custom.startswith(("http://", "https://")):
        pool.append({"url": custom, "title": "Custom Backdrop", "source": "Custom URL"})
    pool.extend(FALLBACK_WALLPAPERS)
    return pool


async def _fetch_and_cache_tv_payload(
    hass: HomeAssistant,
    client: Any,
    settings: dict[str, Any],
    cache_key: str,
    params: dict[str, str],
) -> dict[str, Any] | None:
    res = await async_hub_request(
        hass, client, "GET", "/api/v1/tv/screensaver", params=params
    )
    if res.get("ok") and not res.get("fallback"):
        merged = dict(res)
        merged["settings"] = settings
        if not merged.get("wallpapers"):
            merged["wallpapers"] = _build_fallback_wallpapers(settings)
        _TV_PAYLOAD_CACHE[cache_key] = (asyncio.get_running_loop().time(), merged)
        return merged
    return None


async def async_get_tv_screensaver_payload(
    hass: HomeAssistant,
    client: Any,
    *,
    weather_hint: str = "",
    event_hint: str = "",
) -> dict[str, Any]:
    """Fetch TV screensaver payload with HA-side SWR cache for instant startup."""
    settings = await async_load_tv_settings(hass)
    params = {
        "source": str(settings["wallpaper_source"]),
        "subreddits": str(settings["subreddits"]),
    }
    if weather_hint:
        params["weather"] = weather_hint[:40]
    if event_hint:
        params["event"] = event_hint[:80]

    cache_key = f"{params['source']}:{weather_hint.lower()}"
    now = asyncio.get_running_loop().time()
    cached = _TV_PAYLOAD_CACHE.get(cache_key)
    if cached:
        ts, payload = cached
        age = now - ts
        out = dict(payload)
        out["settings"] = settings
        if age < TV_PAYLOAD_FRESH_TTL:
            return out
        if age < TV_PAYLOAD_STALE_TTL:
            existing = _TV_REFRESH_TASKS.get(cache_key)
            if existing is None or existing.done():
                _TV_REFRESH_TASKS[cache_key] = asyncio.create_task(
                    _fetch_and_cache_tv_payload(
                        hass, client, settings, cache_key, params
                    )
                )
            return out

    fresh = await _fetch_and_cache_tv_payload(hass, client, settings, cache_key, params)
    if fresh is not None:
        return fresh
    if cached:
        out = dict(cached[1])
        out["settings"] = settings
        return out

    fallback_wallpapers = _build_fallback_wallpapers(settings)
    return {
        "ok": True,
        "fallback": True,
        "settings": settings,
        "wallpapers": fallback_wallpapers,
        "insights": [
            {
                "category": "HERMES AMBIENT",
                "icon": "✨",
                "title": "Home Assistant Live Mode",
                "subtitle": "Direkte HA-Entitäten aktiv. Hub-News & AI-Briefing folgen automatisch.",
                "accent_hex": "#38BDF8",
            }
        ],
        "kpis": [f"🖼️ {len(fallback_wallpapers)} Wallpapers"],
    }
