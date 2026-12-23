"""Service registration and handlers for Hermes Agent integration."""

from __future__ import annotations

import logging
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
    CONF_AI_TASK_MAX_TOKENS,
    CONF_AI_TASK_MODEL,
    CONF_AI_TASK_PROMPT,
    CONF_AI_TASK_TEMPERATURE,
    CONF_CHAT_MODEL,
    DATA_CLIENT,
    DATA_COORDINATOR,
    DEFAULT_AI_TASK_MAX_TOKENS,
    DEFAULT_AI_TASK_MODEL,
    DEFAULT_AI_TASK_PROMPT,
    DEFAULT_AI_TASK_TEMPERATURE,
    DEFAULT_CHAT_MODEL,
    DOMAIN,
    SERVICE_ANALYZE_AUTOMATION,
    SERVICE_ANALYZE_CAMERA,
    SERVICE_APPROVE_RUN,
    SERVICE_CREATE_SESSION,
    SERVICE_DELETE_SESSION,
    SERVICE_DIAGNOSE_LOGS,
    SERVICE_EXECUTE_AI_TASK,
    SERVICE_FORK_SESSION,
    SERVICE_GET_RUN_STATUS,
    SERVICE_NOTIFY,
    SERVICE_PAUSE_JOB,
    SERVICE_REFRESH_STATUS,
    SERVICE_RESUME_JOB,
    SERVICE_RUN_JOB,
    SERVICE_RUN_SCRIPT,
    SERVICE_SEND_MESSAGE,
    SERVICE_START_RUN,
    SERVICE_STEER_RUN,
    SERVICE_STOP_RUN,
    SERVICE_SUGGEST_AUTOMATIONS,
)
from .coordinator import HermesAgentDataUpdateCoordinator
from .service_schemas import (
    ANALYZE_AUTOMATION_SCHEMA,
    ANALYZE_CAMERA_SCHEMA,
    APPROVE_RUN_SCHEMA,
    CREATE_SESSION_SCHEMA,
    DELETE_SESSION_SCHEMA,
    DIAGNOSE_LOGS_SCHEMA,
    EXECUTE_AI_TASK_SCHEMA,
    FORK_SESSION_SCHEMA,
    GET_RUN_STATUS_SCHEMA,
    NOTIFY_SCHEMA,
    PAUSE_JOB_SCHEMA,
    REFRESH_STATUS_SCHEMA,
    RESUME_JOB_SCHEMA,
    RUN_JOB_SCHEMA,
    RUN_SCRIPT_SCHEMA,
    SEND_MESSAGE_SCHEMA,
    START_RUN_SCHEMA,
    STEER_RUN_SCHEMA,
    STOP_RUN_SCHEMA,
    SUGGEST_AUTOMATIONS_SCHEMA,
)

_LOGGER = logging.getLogger(__name__)


def _get_entry_context(
    hass: HomeAssistant,
) -> tuple[HermesAgentClient, HermesAgentDataUpdateCoordinator, Any, dict[str, Any]]:
    """Retrieve first configured client, coordinator, entry, and entry_data dict."""
    entries = hass.config_entries.async_entries(DOMAIN)
    if not entries:
        raise HomeAssistantError("No Hermes Agent config entries configured")

    entry = entries[0]
    entry_data = hass.data.get(DOMAIN, {}).get(entry.entry_id, {})
    client: HermesAgentClient | None = entry_data.get(DATA_CLIENT)
    coordinator: HermesAgentDataUpdateCoordinator | None = entry_data.get(
        DATA_COORDINATOR
    )

    if not client or not coordinator:
        raise HomeAssistantError("Hermes Agent client or coordinator not initialized")

    return client, coordinator, entry, entry_data


def async_setup_services(hass: HomeAssistant) -> None:
    """Register all Hermes Agent services."""

    async def _handle_execute_ai_task(call: ServiceCall) -> ServiceResponse:
        """Execute autonomous AI reasoning or task via Hermes Agent."""
        client, coordinator, entry, _ = _get_entry_context(hass)

        prompt = call.data["prompt"]
        model = call.data.get(
            "model",
            entry.options.get(CONF_AI_TASK_MODEL, DEFAULT_AI_TASK_MODEL),
        )
        temperature = call.data.get(
            "temperature",
            entry.options.get(CONF_AI_TASK_TEMPERATURE, DEFAULT_AI_TASK_TEMPERATURE),
        )
        max_tokens = call.data.get(
            "max_tokens",
            entry.options.get(CONF_AI_TASK_MAX_TOKENS, DEFAULT_AI_TASK_MAX_TOKENS),
        )
        system_prompt = call.data.get(
            "system_prompt",
            entry.options.get(CONF_AI_TASK_PROMPT, DEFAULT_AI_TASK_PROMPT),
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]

        try:
            result = await client.async_chat_completion(
                messages=messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            choices = result.get("choices", [])
            response_text = ""
            if choices and "message" in choices[0]:
                response_text = choices[0]["message"].get("content", "")

            return {
                "response": response_text,
                "model": result.get("model", model),
                "usage": result.get("usage", {}),
            }
        except Exception as err:
            _LOGGER.error("Failed to execute AI task with Hermes Agent: %s", err)
            raise HomeAssistantError(f"Hermes Agent error: {err}") from err

    async def _handle_send_message(call: ServiceCall) -> ServiceResponse:
        """Send message into an active Hermes Agent session or chat."""
        client, coordinator, entry, _ = _get_entry_context(hass)

        message = call.data["message"]
        session_id = call.data.get("session_id")
        model = call.data.get(
            "model",
            entry.options.get(CONF_CHAT_MODEL, DEFAULT_CHAT_MODEL),
        )

        try:
            if session_id:
                res = await client.async_send_session_chat(session_id, message)
                return {"response": res, "session_id": session_id}

            messages = [{"role": "user", "content": message}]
            result = await client.async_chat_completion(
                messages=messages,
                model=model,
            )
            choices = result.get("choices", [])
            reply = ""
            if choices and "message" in choices[0]:
                reply = choices[0]["message"].get("content", "")
            return {"response": reply, "model": model}
        except Exception as err:
            _LOGGER.error("Failed to send message to Hermes Agent: %s", err)
            raise HomeAssistantError(f"Hermes Agent send_message error: {err}") from err

    async def _handle_create_session(call: ServiceCall) -> ServiceResponse:
        """Create a new autonomous conversation session."""
        client, coordinator, entry, _ = _get_entry_context(hass)
        title = call.data.get("title")
        prompt = call.data.get("prompt")
        model = call.data.get(
            "model", entry.options.get(CONF_CHAT_MODEL, DEFAULT_CHAT_MODEL)
        )

        try:
            session_data = await client.async_create_session(title=title)
            session_id = session_data.get("id") or session_data.get("session_id")
            first_reply = None
            if prompt and session_id:
                first_reply = await client.async_send_session_chat(session_id, prompt)
            return {
                "session": session_data,
                "session_id": session_id,
                "model": model,
                "initial_reply": first_reply,
            }
        except Exception as err:
            _LOGGER.error("Failed to create session with Hermes Agent: %s", err)
            raise HomeAssistantError(
                f"Hermes Agent create_session error: {err}"
            ) from err

    async def _handle_refresh_status(call: ServiceCall) -> ServiceResponse:
        """Force refresh of Hermes Agent status and telemetry."""
        client, coordinator, entry, _ = _get_entry_context(hass)
        await coordinator.async_refresh()
        return {"success": True, "status": coordinator.data}

    async def _handle_pause_job(call: ServiceCall) -> ServiceResponse:
        """Pause or unpause a background scheduled job."""
        client, coordinator, entry, _ = _get_entry_context(hass)
        job_id = call.data["job_id"]
        try:
            result = await client.async_pause_job(job_id)
            await coordinator.async_request_refresh()
            return {"success": True, "result": result, "job_id": job_id}
        except Exception as err:
            _LOGGER.error("Failed to pause job %s: %s", job_id, err)
            raise HomeAssistantError(f"Error pausing job {job_id}: {err}") from err

    async def _handle_resume_job(call: ServiceCall) -> ServiceResponse:
        """Resume a paused scheduled job."""
        client, coordinator, _, _ = _get_entry_context(hass)
        job_id = call.data["job_id"]
        try:
            result = await client.async_resume_job(job_id)
            await coordinator.async_request_refresh()
            return {"success": True, "result": result, "job_id": job_id}
        except Exception as err:
            _LOGGER.error("Failed to resume job %s: %s", job_id, err)
            raise HomeAssistantError(f"Error resuming job {job_id}: {err}") from err

    async def _handle_run_job(call: ServiceCall) -> ServiceResponse:
        """Trigger an immediate run of a scheduled job."""
        client, coordinator, _, _ = _get_entry_context(hass)
        job_id = call.data["job_id"]
        try:
            result = await client.async_run_job(job_id)
            await coordinator.async_request_refresh()
            return {"success": True, "result": result, "job_id": job_id}
        except Exception as err:
            _LOGGER.error("Failed to run job %s: %s", job_id, err)
            raise HomeAssistantError(f"Error running job {job_id}: {err}") from err

    async def _handle_start_run(call: ServiceCall) -> ServiceResponse:
        """Start a durable background agent run."""
        client, _, entry, _ = _get_entry_context(hass)
        input_text = call.data["input"]
        model = call.data.get(
            "model", entry.options.get(CONF_AI_TASK_MODEL, DEFAULT_AI_TASK_MODEL)
        )
        session_id = call.data.get("session_id")
        deliver = call.data.get("deliver")
        thread_id = call.data.get("thread_id")
        try:
            result = await client.async_start_run(
                input_text=input_text,
                model=model,
                session_id=session_id,
                deliver=deliver,
                thread_id=thread_id,
            )
            return {
                "run": result,
                "run_id": result.get("id"),
                "status": result.get("status"),
            }
        except Exception as err:
            _LOGGER.error("Failed to start run: %s", err)
            raise HomeAssistantError(f"Error starting run: {err}") from err

    async def _handle_run_script(call: ServiceCall) -> ServiceResponse:
        """Execute an allowlisted Hermes script or Oracle VM systemd unit."""
        client, _, _, _ = _get_entry_context(hass)
        mode = call.data["mode"]
        target = call.data["target"]
        args = call.data.get("args")
        wait = bool(call.data.get("wait", True))
        deliver = str(call.data.get("deliver", "local"))
        thread_id = call.data.get("thread_id")
        timeout = int(call.data.get("timeout", 120))
        try:
            return await client.async_run_script(
                mode=mode,
                target=target,
                args=args,
                wait=wait,
                deliver=deliver,
                thread_id=thread_id,
                timeout=timeout,
            )
        except Exception as err:
            _LOGGER.error("Failed to run %s %s: %s", mode, target, err)
            raise HomeAssistantError(f"Error running {mode} {target}: {err}") from err

    async def _handle_get_run_status(call: ServiceCall) -> ServiceResponse:
        """Get status of an asynchronous agent run."""
        client, _, _, _ = _get_entry_context(hass)
        run_id = call.data["run_id"]
        try:
            result = await client.async_get_run(run_id)
            return {
                "run": result,
                "run_id": run_id,
                "status": result.get("status"),
            }
        except Exception as err:
            _LOGGER.error("Failed to get status for run %s: %s", run_id, err)
            raise HomeAssistantError(f"Error fetching run {run_id}: {err}") from err

    async def _handle_stop_run(call: ServiceCall) -> ServiceResponse:
        """Stop/interrupt an ongoing agent run."""
        client, _, _, _ = _get_entry_context(hass)
        run_id = call.data["run_id"]
        try:
            result = await client.async_stop_run(run_id)
            return {"success": True, "result": result, "run_id": run_id}
        except Exception as err:
            _LOGGER.error("Failed to stop run %s: %s", run_id, err)
            raise HomeAssistantError(f"Error stopping run {run_id}: {err}") from err

    async def _handle_steer_run(call: ServiceCall) -> ServiceResponse:
        """Steer or inject instructions into an active run."""
        client, _, _, _ = _get_entry_context(hass)
        run_id = call.data["run_id"]
        message = call.data["message"]
        try:
            result = await client.async_steer_run(run_id, message)
            return {"success": True, "result": result, "run_id": run_id}
        except Exception as err:
            _LOGGER.error("Failed to steer run %s: %s", run_id, err)
            raise HomeAssistantError(f"Error steering run {run_id}: {err}") from err

    async def _handle_approve_run(call: ServiceCall) -> ServiceResponse:
        """Approve or reject tool execution for a run requiring action."""
        client, _, _, _ = _get_entry_context(hass)
        run_id = call.data["run_id"]
        action = call.data.get("action", "approve")
        response = call.data.get("response")
        try:
            result = await client.async_approve_run(run_id, action, response)
            return {"success": True, "result": result, "run_id": run_id}
        except Exception as err:
            _LOGGER.error("Failed to resolve approval for run %s: %s", run_id, err)
            raise HomeAssistantError(f"Error approving run {run_id}: {err}") from err

    async def _handle_fork_session(call: ServiceCall) -> ServiceResponse:
        """Fork an existing conversation session into a branch."""
        client, coordinator, _, _ = _get_entry_context(hass)
        session_id = call.data["session_id"]
        try:
            result = await client.async_fork_session(session_id)
            await coordinator.async_request_refresh()
            return {"success": True, "session": result}
        except Exception as err:
            _LOGGER.error("Failed to fork session %s: %s", session_id, err)
            raise HomeAssistantError(
                f"Error forking session {session_id}: {err}"
            ) from err

    async def _handle_delete_session(call: ServiceCall) -> ServiceResponse:
        """Delete a conversation session."""
        client, coordinator, _, _ = _get_entry_context(hass)
        session_id = call.data["session_id"]
        try:
            await client.async_delete_session(session_id)
            await coordinator.async_request_refresh()
            return {"success": True, "session_id": session_id}
        except Exception as err:
            _LOGGER.error("Failed to delete session %s: %s", session_id, err)
            raise HomeAssistantError(
                f"Error deleting session {session_id}: {err}"
            ) from err

    from .services_ai import build_ai_handlers

    _ai_handlers = build_ai_handlers(hass, _get_entry_context)
    _handle_suggest_automations = _ai_handlers["suggest_automations"]
    _handle_analyze_automation = _ai_handlers["analyze_automation"]
    _handle_diagnose_logs = _ai_handlers["diagnose_logs"]
    _handle_analyze_camera = _ai_handlers["analyze_camera"]
    _handle_notify = _ai_handlers["notify"]
    _handle_get_briefing_context = _ai_handlers["get_briefing_context"]

    service_defs = [
        (SERVICE_NOTIFY, _handle_notify, NOTIFY_SCHEMA),
        (SERVICE_EXECUTE_AI_TASK, _handle_execute_ai_task, EXECUTE_AI_TASK_SCHEMA),
        (SERVICE_SEND_MESSAGE, _handle_send_message, SEND_MESSAGE_SCHEMA),
        (SERVICE_REFRESH_STATUS, _handle_refresh_status, REFRESH_STATUS_SCHEMA),
        (SERVICE_PAUSE_JOB, _handle_pause_job, PAUSE_JOB_SCHEMA),
        (SERVICE_RESUME_JOB, _handle_resume_job, RESUME_JOB_SCHEMA),
        (SERVICE_RUN_JOB, _handle_run_job, RUN_JOB_SCHEMA),
        (SERVICE_START_RUN, _handle_start_run, START_RUN_SCHEMA),
        (SERVICE_GET_RUN_STATUS, _handle_get_run_status, GET_RUN_STATUS_SCHEMA),
        (SERVICE_STOP_RUN, _handle_stop_run, STOP_RUN_SCHEMA),
        (SERVICE_STEER_RUN, _handle_steer_run, STEER_RUN_SCHEMA),
        (SERVICE_APPROVE_RUN, _handle_approve_run, APPROVE_RUN_SCHEMA),
        (SERVICE_FORK_SESSION, _handle_fork_session, FORK_SESSION_SCHEMA),
        (SERVICE_DELETE_SESSION, _handle_delete_session, DELETE_SESSION_SCHEMA),
        (SERVICE_CREATE_SESSION, _handle_create_session, CREATE_SESSION_SCHEMA),
        (
            SERVICE_SUGGEST_AUTOMATIONS,
            _handle_suggest_automations,
            SUGGEST_AUTOMATIONS_SCHEMA,
        ),
        (
            SERVICE_ANALYZE_AUTOMATION,
            _handle_analyze_automation,
            ANALYZE_AUTOMATION_SCHEMA,
        ),
        (SERVICE_DIAGNOSE_LOGS, _handle_diagnose_logs, DIAGNOSE_LOGS_SCHEMA),
        (SERVICE_ANALYZE_CAMERA, _handle_analyze_camera, ANALYZE_CAMERA_SCHEMA),
        (SERVICE_RUN_SCRIPT, _handle_run_script, RUN_SCRIPT_SCHEMA),
        (
            "get_briefing_context",
            _handle_get_briefing_context,
            vol.Schema({vol.Optional("refresh", default=False): cv.boolean}),
        ),
    ]

    for name, handler, schema in service_defs:
        if hass.services.has_service(DOMAIN, name) is not True:
            hass.services.async_register(
                DOMAIN,
                name,
                handler,
                schema=schema,
                supports_response=SupportsResponse.OPTIONAL,
            )

    if hass.services.has_service("notify", "hermes") is not True:
        hass.services.async_register(
            "notify",
            "hermes",
            _handle_notify,
            schema=NOTIFY_SCHEMA,
            supports_response=SupportsResponse.OPTIONAL,
        )


def async_unload_services(hass: HomeAssistant) -> None:
    """Unload all Hermes Agent services."""
    for service in [
        SERVICE_NOTIFY,
        SERVICE_EXECUTE_AI_TASK,
        SERVICE_SEND_MESSAGE,
        SERVICE_REFRESH_STATUS,
        SERVICE_PAUSE_JOB,
        SERVICE_RESUME_JOB,
        SERVICE_RUN_JOB,
        SERVICE_START_RUN,
        SERVICE_GET_RUN_STATUS,
        SERVICE_STOP_RUN,
        SERVICE_STEER_RUN,
        SERVICE_APPROVE_RUN,
        SERVICE_FORK_SESSION,
        SERVICE_DELETE_SESSION,
        SERVICE_CREATE_SESSION,
        SERVICE_SUGGEST_AUTOMATIONS,
        SERVICE_ANALYZE_AUTOMATION,
        SERVICE_DIAGNOSE_LOGS,
        SERVICE_ANALYZE_CAMERA,
        SERVICE_RUN_SCRIPT,
        "get_briefing_context",
    ]:
        if hass.services.has_service(DOMAIN, service):
            hass.services.async_remove(DOMAIN, service)

    if hass.services.has_service("notify", "hermes"):
        hass.services.async_remove("notify", "hermes")
