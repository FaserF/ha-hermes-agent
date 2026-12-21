"""WebSocket API for Hermes Agent console panel."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.core import callback

from .const import DATA_CLIENT, DATA_COORDINATOR, DOMAIN
from .jobs_service import read_omniroute_briefing
from .ws_hub_bridge import (
    async_get_tv_screensaver_payload,
    async_hub_request,
    async_load_tv_settings,
    async_save_tv_settings,
)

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

    @websocket_api.websocket_command({"type": "hermes_agent/tv_screensaver"})
    @websocket_api.async_response
    async def ws_tv_screensaver(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        ctx = _get_client_coord(hass)
        client = ctx[0] if ctx is not None else None
        payload = await async_get_tv_screensaver_payload(hass, client)
        connection.send_result(msg["id"], payload)

    tv_settings_schema: dict[Any, Any] = {
        "type": "hermes_agent/tv_screensaver_settings",
        vol.Optional("settings"): dict,
    }

    @websocket_api.websocket_command(tv_settings_schema)
    @websocket_api.require_admin
    @websocket_api.async_response
    async def ws_tv_screensaver_settings(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        if "settings" in msg and isinstance(msg["settings"], dict):
            saved = await async_save_tv_settings(hass, msg["settings"])
            connection.send_result(msg["id"], {"ok": True, "settings": saved})
            return
        current = await async_load_tv_settings(hass)
        connection.send_result(msg["id"], {"ok": True, "settings": current})

    @websocket_api.websocket_command({"type": "hermes_agent/fleet_status"})
    @websocket_api.require_admin
    @websocket_api.async_response
    async def ws_fleet_status(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        ctx = _get_client_coord(hass)
        client = ctx[0] if ctx is not None else None
        agents = await async_hub_request(hass, client, "GET", "/api/agents")
        conductor = await async_hub_request(
            hass, client, "GET", "/api/conductor/status"
        )
        connection.send_result(
            msg["id"],
            {"ok": True, "agents": agents, "conductor": conductor},
        )

    fleet_action_schema: dict[Any, Any] = {
        "type": "hermes_agent/fleet_action",
        vol.Required("action"): vol.In(["spawn", "cancel", "refresh", "wake"]),
        vol.Optional("target"): str,
        vol.Optional("agent_id"): str,
        vol.Optional("prompt"): str,
        vol.Optional("role"): str,
    }

    @websocket_api.websocket_command(fleet_action_schema)
    @websocket_api.require_admin
    @websocket_api.async_response
    async def ws_fleet_action(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        ctx = _get_client_coord(hass)
        client = ctx[0] if ctx is not None else None
        act = msg["action"]
        payload = {k: v for k, v in msg.items() if k not in ("id", "type")}
        if act == "cancel" and msg.get("agent_id"):
            path = f"/api/agents/{msg['agent_id']}/cancel"
        elif act == "wake":
            path = "/api/devices/wake"
        else:
            path = "/api/agents"
        res = await async_hub_request(hass, client, "POST", path, payload=payload)
        connection.send_result(msg["id"], res)

    @websocket_api.websocket_command({"type": "hermes_agent/queue_and_topology"})
    @websocket_api.require_admin
    @websocket_api.async_response
    async def ws_queue_and_topology(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        ctx = _get_client_coord(hass)
        client = ctx[0] if ctx is not None else None
        queue = await async_hub_request(hass, client, "GET", "/api/queue")
        topology = await async_hub_request(hass, client, "GET", "/api/topology")
        connection.send_result(
            msg["id"], {"ok": True, "queue": queue, "topology": topology}
        )

    device_remote_schema: dict[Any, Any] = {
        "type": "hermes_agent/device_remote",
        vol.Required("action"): str,
        vol.Optional("device"): str,
        vol.Optional("params"): dict,
    }

    @websocket_api.websocket_command(device_remote_schema)
    @websocket_api.require_admin
    @websocket_api.async_response
    async def ws_device_remote(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        ctx = _get_client_coord(hass)
        client = ctx[0] if ctx is not None else None
        payload = {
            "action": msg["action"],
            "device": msg.get("device", ""),
            "params": msg.get("params") or {},
        }
        res = await async_hub_request(
            hass, client, "POST", "/api/devices/action", payload=payload
        )
        connection.send_result(msg["id"], res)

    @websocket_api.websocket_command({"type": "hermes_agent/voice_status"})
    @websocket_api.require_admin
    @websocket_api.async_response
    async def ws_voice_status(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        ctx = _get_client_coord(hass)
        client = ctx[0] if ctx is not None else None
        res = await async_hub_request(hass, client, "GET", "/api/calls/status")
        connection.send_result(msg["id"], res)

    voice_action_schema: dict[Any, Any] = {
        "type": "hermes_agent/voice_action",
        vol.Required("action"): vol.In(["start", "stop", "mute", "unmute", "tts"]),
        vol.Optional("text"): str,
        vol.Optional("target"): str,
    }

    @websocket_api.websocket_command(voice_action_schema)
    @websocket_api.require_admin
    @websocket_api.async_response
    async def ws_voice_action(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        ctx = _get_client_coord(hass)
        client = ctx[0] if ctx is not None else None
        payload = {k: v for k, v in msg.items() if k not in ("id", "type")}
        res = await async_hub_request(
            hass, client, "POST", "/api/calls/action", payload=payload
        )
        connection.send_result(msg["id"], res)

    websocket_api.async_register_command(hass, ws_snapshot)
    websocket_api.async_register_command(hass, ws_run_prompt)
    websocket_api.async_register_command(hass, ws_job_action)
    websocket_api.async_register_command(hass, ws_job_crud)
    websocket_api.async_register_command(hass, ws_omniroute_briefing)
    websocket_api.async_register_command(hass, ws_tv_screensaver)
    websocket_api.async_register_command(hass, ws_tv_screensaver_settings)
    websocket_api.async_register_command(hass, ws_fleet_status)
    websocket_api.async_register_command(hass, ws_fleet_action)
    websocket_api.async_register_command(hass, ws_queue_and_topology)
    websocket_api.async_register_command(hass, ws_device_remote)
    websocket_api.async_register_command(hass, ws_voice_status)
    websocket_api.async_register_command(hass, ws_voice_action)
    hass.data[DATA_WS_REGISTERED] = True
