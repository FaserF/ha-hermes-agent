"""WebSocket API for Hermes Agent console panel."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.core import callback

from .const import DATA_CLIENT, DATA_COORDINATOR, DOMAIN
from .jobs_service import read_omniroute_briefing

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
                "omniroute_briefing": read_omniroute_briefing(hass),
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

    job_crud_schema: dict[Any, Any] = {
        "type": "hermes_agent/job_crud",
        vol.Required("action"): vol.In(["create", "update", "delete", "list"]),
        vol.Optional("job_id"): str,
        vol.Optional("name"): str,
        vol.Optional("schedule"): str,
        vol.Optional("prompt"): str,
        vol.Optional("enabled"): bool,
        vol.Optional("channel"): str,
        vol.Optional("model"): str,
    }

    @websocket_api.websocket_command(job_crud_schema)
    @websocket_api.require_admin
    @websocket_api.async_response
    async def ws_job_crud(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        ctx = _get_client_coord(hass)
        if ctx is None:
            connection.send_error(msg["id"], "not_ready", "Hermes Agent is not loaded")
            return
        client, coord = ctx
        act = msg["action"]
        if act == "list":
            jobs = await client.async_get_jobs()
            connection.send_result(msg["id"], {"jobs": jobs, "count": len(jobs)})
            return
        if act == "create":
            res = await client.async_create_job(
                name=msg["name"],
                schedule=msg["schedule"],
                prompt=msg["prompt"],
                enabled=bool(msg.get("enabled", True)),
                channel=msg.get("channel"),
                model=msg.get("model"),
            )
        elif act == "update":
            fields = {
                k: v
                for k, v in msg.items()
                if k not in ("id", "type", "action", "job_id")
            }
            res = await client.async_update_job(msg["job_id"], **fields)
        else:
            res = await client.async_delete_job(msg["job_id"])
        if coord is not None:
            await coord.async_request_refresh()
        connection.send_result(
            msg["id"], res if isinstance(res, dict) else {"ok": True}
        )

    @websocket_api.websocket_command({"type": "hermes_agent/omniroute_briefing"})
    @websocket_api.require_admin
    @websocket_api.async_response
    async def ws_omniroute_briefing(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        connection.send_result(msg["id"], {"briefing": read_omniroute_briefing(hass)})

    websocket_api.async_register_command(hass, ws_snapshot)
    websocket_api.async_register_command(hass, ws_run_prompt)
    websocket_api.async_register_command(hass, ws_job_action)
    websocket_api.async_register_command(hass, ws_job_crud)
    websocket_api.async_register_command(hass, ws_omniroute_briefing)
    hass.data[DATA_WS_REGISTERED] = True
