"""The Hermes Agent integration."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import aiohttp_client
from homeassistant.helpers import config_validation as cv

from .client import HermesAgentClient
from .const import (
    CONF_API_KEY,
    CONF_API_URL,
    DATA_CLIENT,
    DATA_COORDINATOR,
    DOMAIN,
    LOGGER,
    PLATFORMS,
)
from .coordinator import HermesAgentDataUpdateCoordinator
from .fleet_event_bridge import async_setup_fleet_event_bridge
from .frontend import async_setup_frontend
from .helpers import set_integration_version
from .jobs_service import (
    async_register_job_crud_services,
    async_unload_job_crud_services,
)
from .llm_api import async_setup_llm_api
from .pii_migration import async_sanitize_entry_and_registry
from .services import async_setup_services, async_unload_services
from .ws_api import async_setup_ws_api

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Set up Hermes Agent integration services."""
    hass.data.setdefault(DOMAIN, {})
    async_setup_services(hass)
    async_register_job_crud_services(hass)
    async_setup_ws_api(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Hermes Agent from a config entry."""
    await async_sanitize_entry_and_registry(hass, entry, "Hermes Agent")
    try:
        from homeassistant.loader import async_get_integration

        integration = await async_get_integration(hass, DOMAIN)
        if integration.version:
            set_integration_version(str(integration.version))
    except Exception as err:  # noqa: BLE001
        LOGGER.debug("Could not resolve integration version for %s: %s", DOMAIN, err)

    session = aiohttp_client.async_get_clientsession(hass)
    api_url = entry.data[CONF_API_URL]
    api_key = entry.data.get(CONF_API_KEY)

    from datetime import timedelta

    from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL

    scan_interval_sec = entry.options.get(
        CONF_SCAN_INTERVAL,
        entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
    )
    client = HermesAgentClient(session=session, api_url=api_url, api_key=api_key)
    coordinator = HermesAgentDataUpdateCoordinator(
        hass,
        client,
        update_interval=timedelta(seconds=scan_interval_sec),
    )

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        DATA_CLIENT: client,
        DATA_COORDINATOR: coordinator,
        "client": client,
        "coordinator": coordinator,
    }

    async_setup_services(hass)
    async_register_job_crud_services(hass)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(async_setup_fleet_event_bridge(hass, entry, session))
    entry.async_on_unload(await async_setup_frontend(hass))
    if (unload_llm := await async_setup_llm_api(hass)) is not None:
        entry.async_on_unload(unload_llm)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    entry.async_create_background_task(
        hass,
        coordinator.async_refresh(),
        f"{DOMAIN}_first_refresh_{entry.entry_id}",
    )

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        if not hass.data[DOMAIN]:
            async_unload_services(hass)
            async_unload_job_crud_services(hass)
    return unload_ok


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Handle options update without an unnecessary full reload.

    A full reload is only triggered when scan_interval changes (as the
    coordinator update_interval cannot be modified at runtime), or if
    the coordinator instance is missing. For other changes, simply
    refreshes the coordinator.
    """
    from datetime import timedelta

    from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL

    entry_data = hass.data.get(DOMAIN, {}).get(entry.entry_id, {})
    coordinator = entry_data.get(DATA_COORDINATOR) or entry_data.get("coordinator")
    if coordinator is not None:
        new_scan_interval = entry.options.get(
            CONF_SCAN_INTERVAL,
            entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        )
        if coordinator.update_interval != timedelta(seconds=new_scan_interval):
            await hass.config_entries.async_reload(entry.entry_id)
            return
        await coordinator.async_request_refresh()
    else:
        # Coordinator not found — fall back to full reload
        await hass.config_entries.async_reload(entry.entry_id)
