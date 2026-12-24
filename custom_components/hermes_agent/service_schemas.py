"""Service registration and handlers for Hermes Agent integration."""

from __future__ import annotations

import logging

import homeassistant.helpers.config_validation as cv
import voluptuous as vol

from .const import (
    CANONICAL_TOPICS,
    DEFAULT_PARSE_MODE,
    DEFAULT_TRIAGE_TIER,
    TRIAGE_TIERS,
)

_LOGGER = logging.getLogger(__name__)


NOTIFY_SCHEMA = vol.Schema(
    {
        vol.Required("message"): cv.string,
        vol.Optional("title"): cv.string,
        vol.Optional("thread_id"): cv.string,
        vol.Optional("chat_id"): cv.string,
        vol.Optional("topic"): vol.In(CANONICAL_TOPICS),
        vol.Optional("tag"): cv.string,
        vol.Optional("replace_tag", default=True): cv.boolean,
        vol.Optional("triage_tier", default=DEFAULT_TRIAGE_TIER): vol.In(TRIAGE_TIERS),
        vol.Optional("expandable_details"): cv.string,
        vol.Optional("copy_buttons"): list,
        vol.Optional("checklist"): list,
        vol.Optional("feedback"): cv.boolean,
        vol.Optional("effect"): cv.string,
        vol.Optional("parse_mode", default=DEFAULT_PARSE_MODE): cv.string,
        vol.Optional("enrich", default=True): cv.boolean,
        vol.Optional("inline_keyboard"): vol.Any(list, cv.string),
        vol.Optional("disable_notification", default=False): cv.boolean,
        vol.Optional("data"): dict,
    }
)

EXECUTE_AI_TASK_SCHEMA = vol.Schema(
    {
        vol.Required("prompt"): cv.string,
        vol.Optional("model"): cv.string,
        vol.Optional("temperature"): vol.Coerce(float),
        vol.Optional("max_tokens"): vol.Coerce(int),
        vol.Optional("system_prompt"): cv.string,
    }
)

SEND_MESSAGE_SCHEMA = vol.Schema(
    {
        vol.Required("message"): cv.string,
        vol.Optional("session_id"): cv.string,
        vol.Optional("model"): cv.string,
    }
)

REFRESH_STATUS_SCHEMA = vol.Schema({})

PAUSE_JOB_SCHEMA = vol.Schema(
    {
        vol.Required("job_id"): cv.string,
    }
)

RESUME_JOB_SCHEMA = vol.Schema(
    {
        vol.Required("job_id"): cv.string,
    }
)

RUN_JOB_SCHEMA = vol.Schema(
    {
        vol.Required("job_id"): cv.string,
    }
)

START_RUN_SCHEMA = vol.Schema(
    {
        vol.Required("input"): cv.string,
        vol.Optional("model"): cv.string,
        vol.Optional("session_id"): cv.string,
        vol.Optional("deliver"): cv.string,
        vol.Optional("thread_id"): cv.string,
    }
)

GET_RUN_STATUS_SCHEMA = vol.Schema(
    {
        vol.Required("run_id"): cv.string,
    }
)

STOP_RUN_SCHEMA = vol.Schema(
    {
        vol.Required("run_id"): cv.string,
    }
)

STEER_RUN_SCHEMA = vol.Schema(
    {
        vol.Required("run_id"): cv.string,
        vol.Required("message"): cv.string,
    }
)

APPROVE_RUN_SCHEMA = vol.Schema(
    {
        vol.Required("run_id"): cv.string,
        vol.Optional("action", default="approve"): vol.In(["approve", "reject"]),
        vol.Optional("response"): cv.string,
    }
)

FORK_SESSION_SCHEMA = vol.Schema(
    {
        vol.Required("session_id"): cv.string,
    }
)

DELETE_SESSION_SCHEMA = vol.Schema(
    {
        vol.Required("session_id"): cv.string,
    }
)

CREATE_SESSION_SCHEMA = vol.Schema(
    {
        vol.Optional("title"): cv.string,
        vol.Optional("prompt"): cv.string,
        vol.Optional("model"): cv.string,
    }
)

SUGGEST_AUTOMATIONS_SCHEMA = vol.Schema(
    {
        vol.Optional("domains"): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional("entity_limit", default=30): vol.Coerce(int),
        vol.Optional("custom_prompt"): cv.string,
        vol.Optional("model"): cv.string,
        vol.Optional("send_notification", default=True): cv.boolean,
    }
)

ANALYZE_AUTOMATION_SCHEMA = vol.Schema(
    {
        vol.Optional("automation_entity_id"): cv.entity_id,
        vol.Optional("yaml_content"): cv.string,
        vol.Optional("custom_prompt"): cv.string,
        vol.Optional("model"): cv.string,
    }
)

DIAGNOSE_LOGS_SCHEMA = vol.Schema(
    {
        vol.Optional("log_text"): cv.string,
        vol.Optional("hours_back", default=2): vol.Coerce(int),
        vol.Optional("custom_prompt"): cv.string,
        vol.Optional("model"): cv.string,
    }
)

ANALYZE_CAMERA_SCHEMA = vol.Schema(
    {
        vol.Required("camera_entity_id"): cv.entity_id,
        vol.Optional(
            "prompt",
            default="Describe what you see in this security camera snapshot in detail, highlighting any people, activity, or risks.",
        ): cv.string,
        vol.Optional("model"): cv.string,
    }
)
