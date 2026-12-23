from __future__ import annotations

import base64
import logging
import re
from typing import Any

import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from homeassistant.components import camera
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
    DATA_SUGGESTIONS_SENSOR,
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

_LOGGER = logging.getLogger(__name__)

from .service_schemas import *  # noqa: F403


def build_ai_handlers(hass: HomeAssistant, _get_entry_context: Any) -> dict[str, Any]:
    """Create AI-powered Hermes Agent service handler callables."""

    async def _handle_suggest_automations(call: ServiceCall) -> ServiceResponse:
        """Analyze actual Home Assistant entities and generate smart automation suggestions."""
        client, coordinator, entry, entry_data = _get_entry_context(hass)

        domains_filter = call.data.get("domains")
        entity_limit = call.data.get("entity_limit", 30)
        custom_prompt = call.data.get("custom_prompt")
        model = call.data.get(
            "model", entry.options.get(CONF_AI_TASK_MODEL, DEFAULT_AI_TASK_MODEL)
        )
        send_notification = call.data.get("send_notification", True)

        all_states = hass.states.async_all()
        selected: list[dict[str, Any]] = []

        for st in all_states:
            domain = st.domain
            if domains_filter and domain not in domains_filter:
                continue
            if domain in ["persistent_notification", "zone"]:
                continue
            selected.append(
                {
                    "entity_id": st.entity_id,
                    "state": st.state,
                    "name": st.attributes.get("friendly_name", st.entity_id),
                }
            )
            if len(selected) >= entity_limit:
                break

        entities_summary = "\n".join(
            f"- {e['entity_id']} ({e['name']}): {e['state']}" for e in selected
        )

        system_instruction = (
            "You are Hermes, an autonomous AI specialist for Home Assistant automation engineering. "
            "You analyze real smart home entities, detect automation opportunities, and provide ready-to-use YAML automations. "
            "Return a concise explanation followed by a markdown code block containing valid Home Assistant automation YAML."
        )

        user_msg = (
            f"Here is a sample of {len(selected)} active entities in my Home Assistant environment:\n\n"
            f"{entities_summary}\n\n"
            "Suggest 1-2 practical, high-value, creative automations using these entities. "
            "Ensure the YAML has valid triggers, conditions, and actions."
        )
        if custom_prompt:
            user_msg += f"\nCustom Request / Focus: {custom_prompt}\n"

        messages = [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": user_msg},
        ]

        try:
            resp = await client.async_chat_completion(
                messages=messages,
                model=model,
                temperature=0.7,
                max_tokens=2048,
            )
            choices = resp.get("choices", [])
            content = ""
            if choices and "message" in choices[0]:
                content = str(choices[0]["message"].get("content", ""))

            yaml_match = re.search(r"```(?:yaml)?\s*([\s\S]*?)```", content)
            yaml_block = yaml_match.group(1).strip() if yaml_match else ""
            description = re.sub(r"```(?:yaml)?[\s\S]*?```", "", content).strip()

            sugg_sensor = entry_data.get(DATA_SUGGESTIONS_SENSOR)
            if sugg_sensor:
                sugg_sensor.set_suggestion(
                    description=description,
                    yaml_block=yaml_block,
                    model=model,
                    entities_processed_count=len(selected),
                )

            if send_notification:
                await hass.services.async_call(
                    "persistent_notification",
                    "create",
                    {
                        "title": "Hermes Agent Automation Suggestion",
                        "message": f"{description}\n\n```yaml\n{yaml_block}\n```",
                        "notification_id": "hermes_agent_automation_suggestion",
                    },
                )

            return {
                "description": description,
                "yaml_block": yaml_block,
                "model": model,
                "entities_analyzed": len(selected),
                "raw_response": content,
            }
        except Exception as err:
            _LOGGER.error("Failed to suggest automations: %s", err)
            raise HomeAssistantError(
                f"Hermes Agent suggest_automations error: {err}"
            ) from err

    async def _handle_analyze_automation(call: ServiceCall) -> ServiceResponse:
        """Analyze an automation for potential bugs, improvements, or syntax issues."""
        client, coordinator, entry, _ = _get_entry_context(hass)

        automation_id = call.data.get("automation_entity_id")
        yaml_content = call.data.get("yaml_content")
        custom_prompt = call.data.get("custom_prompt")
        model = call.data.get(
            "model", entry.options.get(CONF_AI_TASK_MODEL, DEFAULT_AI_TASK_MODEL)
        )

        code_to_analyze = ""
        if automation_id:
            state = hass.states.get(automation_id)
            if state:
                code_to_analyze = f"Entity: {automation_id}\nState: {state.state}\nAttributes: {state.attributes}"
            else:
                code_to_analyze = f"Entity {automation_id} (not currently loaded)"
        elif yaml_content:
            code_to_analyze = yaml_content
        else:
            raise HomeAssistantError(
                "Must specify either automation_entity_id or yaml_content"
            )

        user_prompt = (
            f"Analyze this Home Assistant automation for bugs, edge cases, performance improvements, or modern syntax:\n\n"
            f"```yaml\n{code_to_analyze}\n```\n"
        )
        if custom_prompt:
            user_prompt += f"\nSpecific question: {custom_prompt}\n"

        messages = [
            {
                "role": "system",
                "content": (
                    "You are Hermes, a Home Assistant core automation expert. "
                    "Analyze automations rigorously, identify potential race conditions or invalid syntax, "
                    "and provide clean, optimized replacement YAML."
                ),
            },
            {"role": "user", "content": user_prompt},
        ]

        try:
            resp = await client.async_chat_completion(
                messages=messages,
                model=model,
                temperature=0.2,
                max_tokens=3000,
            )
            choices = resp.get("choices", [])
            analysis = (
                choices[0].get("message", {}).get("content", "") if choices else ""
            )
            return {"analysis": analysis, "model": model}
        except Exception as err:
            _LOGGER.error("Failed to analyze automation: %s", err)
            raise HomeAssistantError(
                f"Hermes Agent analyze_automation error: {err}"
            ) from err

    async def _handle_diagnose_logs(call: ServiceCall) -> ServiceResponse:
        """Diagnose system error logs or provided error text."""
        client, coordinator, entry, _ = _get_entry_context(hass)

        log_text = call.data.get("log_text")
        custom_prompt = call.data.get("custom_prompt")
        model = call.data.get(
            "model", entry.options.get(CONF_AI_TASK_MODEL, DEFAULT_AI_TASK_MODEL)
        )

        logs_content = log_text or ""
        if not logs_content:
            system_log = hass.data.get("system_log")
            if system_log and hasattr(system_log, "records"):
                records = [
                    f"[{r.level}] {r.name}: {r.message}"
                    for r in list(system_log.records)[-20:]
                ]
                logs_content = "\n".join(records)

        if not logs_content:
            logs_content = (
                "No direct error log text provided or found in recent system log cache."
            )

        user_prompt = (
            f"Analyze the following Home Assistant error log excerpt:\n\n```text\n{logs_content}\n```\n\n"
            f"Please identify:\n"
            f"1. Root cause of each error\n"
            f"2. Severity (Benign vs Critical)\n"
            f"3. Concrete step-by-step instructions to fix each issue\n"
        )
        if custom_prompt:
            user_prompt += f"\nAdditional Context: {custom_prompt}\n"

        messages = [
            {
                "role": "system",
                "content": (
                    "You are Hermes, senior Python and Home Assistant core debugging expert. "
                    "Diagnose log traces clearly and provide actionable solutions."
                ),
            },
            {"role": "user", "content": user_prompt},
        ]

        try:
            resp = await client.async_chat_completion(
                messages=messages,
                model=model,
                temperature=0.2,
                max_tokens=3000,
            )
            choices = resp.get("choices", [])
            diagnosis = (
                choices[0].get("message", {}).get("content", "") if choices else ""
            )
            return {"diagnosis": diagnosis, "model": model}
        except Exception as err:
            _LOGGER.error("Failed to diagnose logs: %s", err)
            raise HomeAssistantError(
                f"Hermes Agent diagnose_logs error: {err}"
            ) from err

    async def _handle_analyze_camera(call: ServiceCall) -> ServiceResponse:
        """Capture camera frame and analyze image with multimodal Hermes vision."""
        client, coordinator, entry, _ = _get_entry_context(hass)

        camera_entity_id = call.data["camera_entity_id"]
        prompt = call.data.get(
            "prompt",
            "Describe what you see in this security camera snapshot in detail, highlighting any people, activity, or risks.",
        )
        model = call.data.get(
            "model", entry.options.get(CONF_AI_TASK_MODEL, DEFAULT_AI_TASK_MODEL)
        )

        try:
            image_frame = await camera.async_get_image(hass, camera_entity_id)
        except Exception as exc:
            raise HomeAssistantError(
                f"Failed to capture snapshot from {camera_entity_id}: {exc}"
            ) from exc

        b64_image = base64.b64encode(image_frame.content).decode("utf-8")
        data_url = f"data:{image_frame.content_type};base64,{b64_image}"

        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            }
        ]

        try:
            resp = await client.async_chat_completion(
                messages=messages,
                model=model,
                temperature=0.3,
                max_tokens=2048,
            )
            choices = resp.get("choices", [])
            analysis = (
                choices[0].get("message", {}).get("content", "") if choices else ""
            )
            return {
                "camera_entity_id": camera_entity_id,
                "analysis": analysis,
                "model": model,
            }
        except Exception as err:
            _LOGGER.error("Failed to analyze camera snapshot: %s", err)
            raise HomeAssistantError(
                f"Hermes Agent analyze_camera error: {err}"
            ) from err

    async def _handle_notify(call: ServiceCall) -> ServiceResponse:
        """Send enriched notification to Telegram via Hermes Agent."""
        client, _, _, _ = _get_entry_context(hass)
        message = call.data["message"]
        title = call.data.get("title")
        thread_id = call.data.get("thread_id", "305748")
        chat_id = call.data.get("chat_id", "649657901")
        enrich = call.data.get("enrich", True)
        inline_keyboard = call.data.get("inline_keyboard")
        disable_notification = call.data.get("disable_notification", False)
        data = call.data.get("data")

        try:
            return await client.async_send_notification(
                message=message,
                title=title,
                thread_id=thread_id,
                chat_id=chat_id,
                enrich=enrich,
                inline_keyboard=inline_keyboard,
                disable_notification=disable_notification,
                data=data,
            )
        except Exception as err:
            _LOGGER.error(
                "Failed to send notification via hermes_agent.notify: %s", err
            )
            raise HomeAssistantError(f"Hermes Agent notify error: {err}") from err

    async def _handle_get_briefing_context(call: ServiceCall) -> ServiceResponse:
        """Fetch compact personalized Hermes briefing context for HA morning/evening briefings."""
        client, _, _, _ = _get_entry_context(hass)
        force = bool(call.data.get("refresh", False))
        return await client.async_get_briefing_context(force_refresh=force)

    # Register all services

    return {
        "suggest_automations": _handle_suggest_automations,
        "analyze_automation": _handle_analyze_automation,
        "diagnose_logs": _handle_diagnose_logs,
        "analyze_camera": _handle_analyze_camera,
        "notify": _handle_notify,
        "get_briefing_context": _handle_get_briefing_context,
    }
