"""WebSocket API for Hermes Agent console panel."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.core import callback

from .const import DATA_CLIENT, DATA_COORDINATOR, DOMAIN

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

DATA_WS_REGISTERED = f"{DOMAIN}_ws_registered"


def _get_client_coord(hass: HomeAssistant) -> tuple[Any, Any] | None:
    for edata in hass.data.get(DOMAIN, {}).values():
        if isinstance(edata, dict) and DATA_CLIENT in edata:
            return edata[DATA_CLIENT], edata.get(DATA_COORDINATOR)
    return None


@callback
def async_setup_ws_api(hass: HomeAssistant) -> None:
    """Register Hermes Agent WebSocket commands once."""
    if DATA_WS_REGISTERED in hass.data:
        return
    try:
        from homeassistant.components import websocket_api
    except ImportError:
        return

    @websocket_api.websocket_command({"type": "hermes_agent/snapshot"})
    @websocket_api.require_admin
    @websocket_api.async_response
    async def ws_snapshot(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        ctx = _get_client_coord(hass)
        if ctx is None:
            connection.send_error(msg["id"], "not_ready", "Hermes Agent is not loaded")
            return
        client, coord = ctx
        data = getattr(coord, "data", {}) or {}
        sessions = await client.async_get_sessions()
        jobs = await client.async_get_jobs()
        connection.send_result(
            msg["id"],
            {
                "online": bool(getattr(coord, "last_update_success", True)),
                "models_count": len(data.get("models", [])),
                "skills_count": len(data.get("skills", [])),
                "toolsets_count": len(data.get("toolsets", [])),
                "sessions": sessions[:20],
                "jobs": jobs[:30],
            },
        )

    run_prompt_schema: dict[Any, Any] = {
        "type": "hermes_agent/run_prompt",
        vol.Required("prompt"): str,
    }

    @websocket_api.websocket_command(run_prompt_schema)
    @websocket_api.require_admin
    @websocket_api.async_response
    async def ws_run_prompt(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        ctx = _get_client_coord(hass)
        if ctx is None:
            connection.send_error(msg["id"], "not_ready", "Hermes Agent is not loaded")
            return
        client, _ = ctx
        res = await client.async_chat_completion(
            messages=[{"role": "user", "content": msg["prompt"]}]
        )
        content = (
            res.get("choices", [{}])[0].get("message", {}).get("content", "")
            if isinstance(res, dict)
            else str(res)
        )
        connection.send_result(msg["id"], {"response": content})

    job_action_schema: dict[Any, Any] = {
        "type": "hermes_agent/job_action",
        vol.Required("job_id"): str,
        vol.Required("action"): vol.In(["run", "pause", "resume"]),
    }

    @websocket_api.websocket_command(job_action_schema)
    @websocket_api.require_admin
    @websocket_api.async_response
    async def ws_job_action(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        ctx = _get_client_coord(hass)
        if ctx is None:
            connection.send_error(msg["id"], "not_ready", "Hermes Agent is not loaded")
            return
        client, _ = ctx
        act, jid = msg["action"], msg["job_id"]
        if act == "run":
            res = await client.async_run_job(jid)
        elif act == "pause":
            res = await client.async_pause_job(jid)
        else:
            res = await client.async_resume_job(jid)
        connection.send_result(
            msg["id"], res if isinstance(res, dict) else {"ok": True}
        )

    websocket_api.async_register_command(hass, ws_snapshot)
    websocket_api.async_register_command(hass, ws_run_prompt)
    websocket_api.async_register_command(hass, ws_job_action)
    hass.data[DATA_WS_REGISTERED] = True
