"""Cron / Job CRUD services and optional OmniRoute synergy helpers."""

from __future__ import annotations

from typing import Any

import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.exceptions import HomeAssistantError

from .client import HermesAgentClient
from .const import (
    DATA_CLIENT,
    DATA_COORDINATOR,
    DOMAIN,
    SERVICE_CREATE_JOB,
    SERVICE_DELETE_JOB,
    SERVICE_LIST_JOBS,
    SERVICE_UPDATE_JOB,
)

CREATE_JOB_SCHEMA = vol.Schema(
    {
        vol.Required("name"): cv.string,
        vol.Required("schedule"): cv.string,
        vol.Required("prompt"): cv.string,
        vol.Optional("enabled", default=True): cv.boolean,
        vol.Optional("channel"): cv.string,
        vol.Optional("model"): cv.string,
    }
)

UPDATE_JOB_SCHEMA = vol.Schema(
    {
        vol.Required("job_id"): cv.string,
        vol.Optional("name"): cv.string,
        vol.Optional("schedule"): cv.string,
        vol.Optional("prompt"): cv.string,
        vol.Optional("enabled"): cv.boolean,
        vol.Optional("channel"): cv.string,
        vol.Optional("model"): cv.string,
    }
)

DELETE_JOB_SCHEMA = vol.Schema(
    {
        vol.Required("job_id"): cv.string,
    }
)

LIST_JOBS_SCHEMA = vol.Schema({})


def _get_primary_entry_data(hass: HomeAssistant) -> dict[str, Any]:
    entries = hass.config_entries.async_entries(DOMAIN)
    if not entries:
        raise HomeAssistantError("No Hermes Agent config entries configured")
    data = hass.data.get(DOMAIN, {}).get(entries[0].entry_id, {})
    if not data.get(DATA_CLIENT):
        raise HomeAssistantError("Hermes Agent client is not ready")
    return data


def read_omniroute_briefing(hass: HomeAssistant) -> dict[str, Any] | None:
    """Optionally read the live OmniRoute Home Briefing sensor if installed."""
    for state in hass.states.async_all():
        if state.entity_id.startswith("sensor.omniroute") and state.entity_id.endswith(
            "_home_briefing"
        ):
            attrs = dict(state.attributes or {})
            if state.state in ("unknown", "unavailable", ""):
                return None
            return {
                "entity_id": state.entity_id,
                "headline": state.state,
                "summary": attrs.get("summary", ""),
                "priority": attrs.get("priority", "info"),
                "suggested_actions": attrs.get("suggested_actions", []),
                "anomalies": attrs.get("anomalies", []),
                "generated_at": attrs.get("generated_at"),
                "model": attrs.get("model"),
            }
    return None


def async_register_job_crud_services(hass: HomeAssistant) -> None:
    """Register Cron/Job CRUD services for Hermes Agent."""

    async def _handle_create_job(call: ServiceCall) -> ServiceResponse:
        data = _get_primary_entry_data(hass)
        client: HermesAgentClient = data[DATA_CLIENT]
        res = await client.async_create_job(
            name=call.data["name"],
            schedule=call.data["schedule"],
            prompt=call.data["prompt"],
            enabled=bool(call.data.get("enabled", True)),
            channel=call.data.get("channel"),
            model=call.data.get("model"),
        )
        coord = data.get(DATA_COORDINATOR)
        if coord is not None:
            await coord.async_request_refresh()
        return res if isinstance(res, dict) else {"ok": True}

    async def _handle_update_job(call: ServiceCall) -> ServiceResponse:
        data = _get_primary_entry_data(hass)
        client: HermesAgentClient = data[DATA_CLIENT]
        fields = {k: v for k, v in call.data.items() if k != "job_id"}
        res = await client.async_update_job(call.data["job_id"], **fields)
        coord = data.get(DATA_COORDINATOR)
        if coord is not None:
            await coord.async_request_refresh()
        return res if isinstance(res, dict) else {"ok": True}

    async def _handle_delete_job(call: ServiceCall) -> ServiceResponse:
        data = _get_primary_entry_data(hass)
        client: HermesAgentClient = data[DATA_CLIENT]
        res = await client.async_delete_job(call.data["job_id"])
        coord = data.get(DATA_COORDINATOR)
        if coord is not None:
            await coord.async_request_refresh()
        return res if isinstance(res, dict) else {"ok": True}

    async def _handle_list_jobs(call: ServiceCall) -> ServiceResponse:
        data = _get_primary_entry_data(hass)
        client: HermesAgentClient = data[DATA_CLIENT]
        jobs = await client.async_get_jobs()
        return {"count": len(jobs), "jobs": list(jobs)}  # type: ignore[dict-item]

    registrations = (
        (SERVICE_CREATE_JOB, _handle_create_job, CREATE_JOB_SCHEMA),
        (SERVICE_UPDATE_JOB, _handle_update_job, UPDATE_JOB_SCHEMA),
        (SERVICE_DELETE_JOB, _handle_delete_job, DELETE_JOB_SCHEMA),
        (SERVICE_LIST_JOBS, _handle_list_jobs, LIST_JOBS_SCHEMA),
    )
    for name, handler, schema in registrations:
        if not hass.services.has_service(DOMAIN, name):
            hass.services.async_register(
                DOMAIN,
                name,
                handler,
                schema=schema,
                supports_response=SupportsResponse.OPTIONAL,
            )


def async_unload_job_crud_services(hass: HomeAssistant) -> None:
    """Remove Cron/Job CRUD services."""
    for name in (
        SERVICE_CREATE_JOB,
        SERVICE_UPDATE_JOB,
        SERVICE_DELETE_JOB,
        SERVICE_LIST_JOBS,
    ):
        if hass.services.has_service(DOMAIN, name):
            hass.services.async_remove(DOMAIN, name)
