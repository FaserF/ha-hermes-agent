"""Bridge Home Assistant AGY Headless & Paseo bus events to Hermes plugin webhooks."""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback

from .const import (
    CONF_API_KEY,
    CONF_API_URL,
    CONF_ENABLE_FLEET_EVENT_BRIDGE,
    CONF_FLEET_EVENT_BRIDGE_DOMAINS,
    CONF_PLUGIN_API_URL,
    DEFAULT_ENABLE_FLEET_EVENT_BRIDGE,
    DEFAULT_FLEET_EVENT_BRIDGE_DOMAINS,
    DEFAULT_PLUGIN_API_URL,
    LOGGER,
)

DOMAIN_EVENT_MAP: dict[str, tuple[str, ...]] = {
    "agy_headless": (
        "agy_headless_approval_required",
        "agy_headless_tos_alert",
        "agy_headless_quota_exhausted",
        "agy_headless_account_switched",
        "agy_headless_unfinished_task",
        "agy_headless_supervisor_healed",
    ),
    "paseo": (
        "paseo_permission_requested",
        "paseo_agent_completed",
        "paseo_agent_failed",
    ),
}


def _dedup_fingerprint(event_type: str, data: dict[str, Any]) -> str:
    raw = json.dumps({"t": event_type, "d": data}, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def async_setup_fleet_event_bridge(
    hass: HomeAssistant,
    entry: ConfigEntry,
    session: aiohttp.ClientSession,
) -> Callable[[], None]:
    """Subscribe to configured fleet events and forward them to faserf-agy-suite."""
    opts = {**entry.data, **entry.options}
    if not opts.get(CONF_ENABLE_FLEET_EVENT_BRIDGE, DEFAULT_ENABLE_FLEET_EVENT_BRIDGE):
        return lambda: None

    raw_domains = str(
        opts.get(CONF_FLEET_EVENT_BRIDGE_DOMAINS, DEFAULT_FLEET_EVENT_BRIDGE_DOMAINS)
        or ""
    )
    domains = [d.strip().lower() for d in raw_domains.split(",") if d.strip()]
    events: list[str] = []
    for dom in domains:
        events.extend(DOMAIN_EVENT_MAP.get(dom, ()))
    if not events:
        return lambda: None

    base_url = str(
        opts.get(CONF_PLUGIN_API_URL, DEFAULT_PLUGIN_API_URL)
        or opts.get(CONF_API_URL)
        or ""
    ).strip().rstrip("/")
    if not base_url:
        return lambda: None

    target_url = f"{base_url}/api/plugins/faserf-agy-suite/webhooks/ha"
    api_key = str(opts.get(CONF_API_KEY) or "").strip()
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    seen: dict[str, float] = {}
    unsubs: list[Callable[[], None]] = []

    async def _forward(event_type: str, payload: dict[str, Any]) -> None:
        try:
            async with session.post(
                target_url,
                json=payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=8),
            ) as resp:
                if resp.status >= 400:
                    LOGGER.debug(
                        "Fleet event bridge %s -> HTTP %s", event_type, resp.status
                    )
        except (aiohttp.ClientError, TimeoutError) as err:
            LOGGER.debug("Fleet event bridge forward skipped for %s: %s", event_type, err)

    @callback
    def _on_event(event: Event) -> None:
        now = time.time()
        expired = [k for k, ts in seen.items() if now - ts > 30.0]
        for k in expired:
            seen.pop(k, None)
        data = dict(event.data) if isinstance(event.data, dict) else {}
        fp = _dedup_fingerprint(event.event_type, data)
        if fp in seen:
            return
        seen[fp] = now
        payload = {"event_id": fp, "event_type": event.event_type, **data}
        hass.async_create_task(_forward(event.event_type, payload))

    for ev_name in dict.fromkeys(events):
        unsubs.append(hass.bus.async_listen(ev_name, _on_event))

    def _cleanup() -> None:
        for unsub in unsubs:
            try:
                unsub()
            except Exception as err:  # noqa: BLE001
                LOGGER.debug("Fleet event bridge unsub error: %s", err)

    return _cleanup
