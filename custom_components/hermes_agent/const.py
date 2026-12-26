"""Constants for the Hermes Agent integration."""

from __future__ import annotations

import logging
from typing import Final

from homeassistant.const import Platform

DOMAIN: Final = "hermes_agent"
LOGGER: Final = logging.getLogger(__package__)

DEFAULT_NAME: Final = "Hermes Agent"
DEFAULT_API_URL: Final = "http://127.0.0.1:8642"
DEFAULT_MANUFACTURER: Final = "Nous Research"
DEFAULT_MODEL: Final = "Hermes Agent"

DATA_COORDINATOR: Final = "coordinator"
DATA_CLIENT: Final = "client"

# Configuration keys
CONF_API_URL: Final = "api_url"
CONF_API_KEY: Final = "api_key"

# Conversation options
CONF_CHAT_MODEL: Final = "chat_model"
CONF_PROMPT: Final = "prompt"
CONF_TEMPERATURE: Final = "temperature"
CONF_TOP_P: Final = "top_p"
CONF_MAX_TOKENS: Final = "max_tokens"
CONF_LLM_HASS_API: Final = "llm_hass_api"

# AI Task options
CONF_AI_TASK_MODEL: Final = "ai_task_model"
CONF_AI_TASK_PROMPT: Final = "ai_task_prompt"
CONF_AI_TASK_TEMPERATURE: Final = "ai_task_temperature"
CONF_AI_TASK_MAX_TOKENS: Final = "ai_task_max_tokens"

# Switch options
CONF_AUTONOMOUS_EXECUTION: Final = "autonomous_execution"
CONF_TELEMETRY: Final = "telemetry"
CONF_SCAN_INTERVAL: Final = "scan_interval"

# Default values
DEFAULT_SCAN_INTERVAL: Final = 180  # seconds (3 minutes)
DEFAULT_CHAT_MODEL: Final = "hermes-agent"
DEFAULT_AI_TASK_MODEL: Final = "hermes-agent"
DEFAULT_TEMPERATURE: Final = 0.7
DEFAULT_TOP_P: Final = 1.0
DEFAULT_MAX_TOKENS: Final = 2048
DEFAULT_AI_TASK_TEMPERATURE: Final = 0.2
DEFAULT_AI_TASK_MAX_TOKENS: Final = 4096
DEFAULT_AUTONOMOUS_EXECUTION: Final = True
DEFAULT_TELEMETRY: Final = True

DEFAULT_PROMPT: Final = (
    "You are Hermes, an intelligent autonomous AI assistant for Home Assistant. "
    "Answer concisely and use the provided tools to interact with devices."
)
DEFAULT_AI_TASK_PROMPT: Final = (
    "You are Hermes, an autonomous AI specialist for complex reasoning, analysis, "
    "and task execution in Home Assistant."
)

# Supported platforms
PLATFORM_AI_TASK: Final = "ai_task"
PLATFORMS: Final[list[Platform | str]] = [
    Platform.CONVERSATION,
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SELECT,
    Platform.SWITCH,
    Platform.NUMBER,
    Platform.CALENDAR,
    Platform.UPDATE,
    PLATFORM_AI_TASK,
]

# Services
SERVICE_NOTIFY: Final = "notify"
SERVICE_EXECUTE_AI_TASK: Final = "execute_ai_task"
SERVICE_SEND_MESSAGE: Final = "send_message"
SERVICE_REFRESH_STATUS: Final = "refresh_status"
SERVICE_PAUSE_JOB: Final = "pause_job"
SERVICE_RESUME_JOB: Final = "resume_job"
SERVICE_RUN_JOB: Final = "run_job"
SERVICE_START_RUN: Final = "start_run"
SERVICE_GET_RUN_STATUS: Final = "get_run_status"
SERVICE_STOP_RUN: Final = "stop_run"
SERVICE_STEER_RUN: Final = "steer_run"
SERVICE_APPROVE_RUN: Final = "approve_run"
SERVICE_FORK_SESSION: Final = "fork_session"
SERVICE_DELETE_SESSION: Final = "delete_session"
SERVICE_SUGGEST_AUTOMATIONS: Final = "suggest_automations"
SERVICE_ANALYZE_AUTOMATION: Final = "analyze_automation"
SERVICE_DIAGNOSE_LOGS: Final = "diagnose_logs"
SERVICE_ANALYZE_CAMERA: Final = "analyze_camera"
SERVICE_CREATE_SESSION: Final = "create_session"
SERVICE_CREATE_JOB: Final = "create_job"
SERVICE_UPDATE_JOB: Final = "update_job"
SERVICE_DELETE_JOB: Final = "delete_job"
SERVICE_LIST_JOBS: Final = "list_jobs"

DATA_SUGGESTIONS_SENSOR: Final = "suggestions_sensor"
DATA_AUTOPILOT_SENSOR: Final = "autopilot_decision_sensor"
DATA_LAST_AUTOPILOT_ACTION: Final = "last_autopilot_action"
EVENT_AUTOPILOT_UNDO: Final = "hermes_agent_autopilot_undo"

# Autopilot options & defaults
AUTOPILOT_MODES: Final[tuple[str, ...]] = (
    "off",
    "learn_only",
    "suggest",
    "comfort_autopilot",
    "full_autonomous",
)
CONF_AUTOPILOT_MODE: Final = "autopilot_mode"
DEFAULT_AUTOPILOT_MODE: Final = "comfort_autopilot"

AUTOPILOT_DOMAINS: Final[tuple[str, ...]] = (
    "lighting",
    "climate",
    "appliances_pv",
    "media_handoff",
    "notifications",
    "infra_healing",
)
CONF_AUTOPILOT_DOMAIN_PREFIX: Final = "autopilot_domain_"
CONF_MANUAL_OVERRIDE_COOLDOWN: Final = "manual_override_cooldown"
DEFAULT_MANUAL_OVERRIDE_COOLDOWN: Final = 60

# Max tool calling iterations in conversation agent
MAX_TOOL_ITERATIONS: Final = 10

# System 1 Pre-Router & Dual-AI options (generic OpenAI-compatible endpoint)
CONF_DUAL_AI_ENABLED: Final = "dual_ai_enabled"
CONF_SYS1_API_URL: Final = "sys1_api_url"
CONF_SYS1_API_KEY: Final = "sys1_api_key"
CONF_SYS1_MODEL: Final = "sys1_model"
CONF_SYS1_PROMPT: Final = "sys1_prompt"
CONF_SYS1_TEMPERATURE: Final = "sys1_temperature"
CONF_SYS1_MAX_TOKENS: Final = "sys1_max_tokens"
CONF_SYS1_TIMEOUT: Final = "sys1_timeout"
CONF_DUAL_AI_EXPOSED_ONLY: Final = "dual_ai_exposed_only"
CONF_DUAL_AI_GRANULARITY: Final = "dual_ai_granularity"
CONF_DUAL_AI_MAX_CHOICES: Final = "dual_ai_max_choices"
CONF_DUAL_AI_FAST_CONFIRM: Final = "dual_ai_fast_confirm"
CONF_ENABLE_FLEET_EVENT_BRIDGE: Final = "enable_fleet_event_bridge"
CONF_FLEET_EVENT_BRIDGE_DOMAINS: Final = "fleet_event_bridge_domains"
CONF_PLUGIN_API_URL: Final = "plugin_api_url"

DEFAULT_DUAL_AI_ENABLED: Final = False
DEFAULT_ENABLE_FLEET_EVENT_BRIDGE: Final = True
DEFAULT_FLEET_EVENT_BRIDGE_DOMAINS: Final = "agy_headless,paseo"
DEFAULT_PLUGIN_API_URL: Final = ""
DEFAULT_SYS1_API_URL: Final = ""
DEFAULT_SYS1_API_KEY: Final = ""
DEFAULT_SYS1_MODEL: Final = ""
DEFAULT_SYS1_TEMPERATURE: Final = 0.0
DEFAULT_SYS1_MAX_TOKENS: Final = 120
DEFAULT_SYS1_TIMEOUT: Final = 15.0
DEFAULT_DUAL_AI_EXPOSED_ONLY: Final = True
DEFAULT_DUAL_AI_GRANULARITY: Final = "full"
DEFAULT_DUAL_AI_MAX_CHOICES: Final = 255
DEFAULT_DUAL_AI_FAST_CONFIRM: Final = True
DEFAULT_SYS1_PROMPT: Final = (
    "You are a smart home router. The user is in '{room}' speaking via '{device}'. "
    "Pick the single most appropriate action from the choices to fulfill the command. "
    "If the user asks a general question or needs Hermes Agent reasoning, select 'CHAT'."
)

# Canonical Bot API 9.x notification topics (slugs only; numeric IDs live on the gateway)
CANONICAL_TOPICS: Final[tuple[str, ...]] = (
    "infra",
    "code",
    "smarthome",
    "comms",
    "qa",
    "finance",
    "devices",
    "commute",
    "janitor",
    "assistant",
)
TRIAGE_TIERS: Final[tuple[str, ...]] = ("urgent", "normal", "digest")
DEFAULT_TRIAGE_TIER: Final = "normal"
DEFAULT_PARSE_MODE: Final = "HTML"

# Attributes
ATTR_LATENCY_MS: Final = "latency_ms"
ATTR_ACTIVE_MODELS: Final = "active_models"
ATTR_TOTAL_MODELS: Final = "total_models"
ATTR_PROMPT_TOKENS: Final = "prompt_tokens"
ATTR_COMPLETION_TOKENS: Final = "completion_tokens"
ATTR_TOTAL_TOKENS: Final = "total_tokens"
ATTR_SESSION_ID: Final = "session_id"
ATTR_GATEWAY_STATE: Final = "gateway_state"
