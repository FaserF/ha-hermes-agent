"""Pytest configuration and fixtures for the Hermes Agent integration tests."""

import sys
import types
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

TESTS_DIR = str(Path(__file__).resolve().parent)
if TESTS_DIR not in sys.path:
    sys.path.insert(0, TESTS_DIR)

from ha_mock_helpers import (
    MockConfigFlow,
    MockCoordinatorEntity,
    MockDataUpdateCoordinator,
    MockEntity,
    MockEntityDescription,
    MockOptionsFlow,
    mock_submodule,
)

# Setup homeassistant mock structure
mock_submodule("homeassistant.const")
mock_submodule("homeassistant.core")
mock_submodule("homeassistant.exceptions")
mock_submodule("homeassistant.data_entry_flow")
mock_submodule("homeassistant.config_entries")
mock_submodule("homeassistant.helpers.update_coordinator")
mock_submodule("homeassistant.helpers.entity")
mock_submodule("homeassistant.helpers.entity_platform")
mock_submodule("homeassistant.helpers.aiohttp_client")
mock_submodule("homeassistant.helpers.config_validation")
mock_submodule("homeassistant.helpers.template")
mock_submodule("homeassistant.helpers.selector")
mock_submodule("homeassistant.helpers.llm")
mock_submodule("homeassistant.components.sensor")
mock_submodule("homeassistant.components.binary_sensor")
mock_submodule("homeassistant.components.button")
mock_submodule("homeassistant.components.select")
mock_submodule("homeassistant.components.switch")
mock_submodule("homeassistant.components.number")
mock_submodule("homeassistant.components.diagnostics")
mock_submodule("homeassistant.components.conversation")
mock_submodule("homeassistant.components.notify")
mock_submodule("homeassistant.helpers.device_registry")
mock_submodule("homeassistant.helpers.entity_registry")
mock_submodule("homeassistant.helpers.storage")
mock_submodule("homeassistant.components.websocket_api")
mock_submodule("homeassistant.components.calendar")
mock_submodule("faserf_ha_templates")
mock_submodule("faserf_ha_templates.panel_loader")
mock_submodule("faserf_ha_templates.config_flow_base")
sys.modules[
    "faserf_ha_templates.panel_loader"
].async_setup_ha_panel_frontend = AsyncMock(return_value=lambda: None)


@dataclass
class MockCalendarEvent:
    """Lightweight CalendarEvent mock."""

    summary: str
    start: Any
    end: Any
    description: str | None = None
    uid: str | None = None


class MockCalendarEntity(MockEntity):
    """Lightweight CalendarEntity mock."""


sys.modules["homeassistant.components.calendar"].CalendarEvent = MockCalendarEvent
sys.modules["homeassistant.components.calendar"].CalendarEntity = MockCalendarEntity

# Assign standard attributes
ha_const = sys.modules["homeassistant.const"]
ha_const.Platform = types.SimpleNamespace(
    UPDATE="update",
    CONVERSATION="conversation",
    SENSOR="sensor",
    BINARY_SENSOR="binary_sensor",
    BUTTON="button",
    SELECT="select",
    SWITCH="switch",
    NUMBER="number",
    NOTIFY="notify",
    CALENDAR="calendar",
)
ha_const.CONF_NAME = "name"
ha_const.EntityCategory = types.SimpleNamespace(
    DIAGNOSTIC="diagnostic",
    CONFIG="config",
)

ha_core = sys.modules["homeassistant.core"]
ha_core.HomeAssistant = MagicMock
ha_core.ServiceCall = MagicMock
ha_core.SupportsResponse = types.SimpleNamespace(
    NONE="none",
    OPTIONAL="optional",
    ONLY="only",
)
ha_core.callback = lambda fn: fn

ha_exc = sys.modules["homeassistant.exceptions"]


class MockHomeAssistantError(Exception):
    pass


ha_exc.HomeAssistantError = MockHomeAssistantError


class MockUpdateFailed(MockHomeAssistantError):
    pass


coord_module = sys.modules["homeassistant.helpers.update_coordinator"]
coord_module.DataUpdateCoordinator = MockDataUpdateCoordinator
coord_module.CoordinatorEntity = MockCoordinatorEntity
coord_module.UpdateFailed = MockUpdateFailed

entity_module = sys.modules["homeassistant.helpers.entity"]
entity_module.Entity = MockEntity

sensor_module = sys.modules["homeassistant.components.sensor"]


class MockSensorEntity(MockEntity):
    _attr_native_value: Any = None
    _attr_native_unit_of_measurement: str | None = None
    _attr_state_class: Any = None
    _attr_device_class: Any = None

    @property
    def native_value(self) -> Any:
        return self._attr_native_value


sensor_module.SensorEntity = MockSensorEntity
sensor_module.SensorEntityDescription = MockEntityDescription
sensor_module.SensorStateClass = types.SimpleNamespace(
    MEASUREMENT="measurement",
    TOTAL="total",
    TOTAL_INCREASING="total_increasing",
)
sensor_module.SensorDeviceClass = types.SimpleNamespace(
    DURATION="duration",
    DATA_SIZE="data_size",
)

# Binary Sensor module
bs_module = sys.modules["homeassistant.components.binary_sensor"]


class MockBinarySensorEntity(MockEntity):
    _attr_is_on: bool = False

    @property
    def is_on(self) -> bool:
        return self._attr_is_on


bs_module.BinarySensorEntity = MockBinarySensorEntity
bs_module.BinarySensorEntityDescription = MockEntityDescription
bs_module.BinarySensorDeviceClass = types.SimpleNamespace(
    CONNECTIVITY="connectivity",
    PROBLEM="problem",
    RUNNING="running",
)

# Button module
btn_module = sys.modules["homeassistant.components.button"]


class MockButtonEntity(MockEntity):
    async def async_press(self) -> None:
        pass


btn_module.ButtonEntity = MockButtonEntity
btn_module.ButtonEntityDescription = MockEntityDescription
btn_module.ButtonDeviceClass = types.SimpleNamespace(
    RESTART="restart",
    UPDATE="update",
)

# Select module
select_module = sys.modules["homeassistant.components.select"]


class MockSelectEntity(MockEntity):
    _attr_current_option: str | None = None
    _attr_options: list[str] = []

    @property
    def current_option(self) -> str | None:
        return self._attr_current_option

    @property
    def options(self) -> list[str]:
        return self._attr_options

    async def async_select_option(self, option: str) -> None:
        self._attr_current_option = option


select_module.SelectEntity = MockSelectEntity
select_module.SelectEntityDescription = MockEntityDescription

# Switch module
switch_module = sys.modules["homeassistant.components.switch"]


class MockSwitchEntity(MockEntity):
    _attr_is_on: bool = False

    @property
    def is_on(self) -> bool:
        return self._attr_is_on

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._attr_is_on = True

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._attr_is_on = False


switch_module.SwitchEntity = MockSwitchEntity
switch_module.SwitchEntityDescription = MockEntityDescription

# Number module
number_module = sys.modules["homeassistant.components.number"]


class MockNumberEntity(MockEntity):
    _attr_native_value: float | None = None

    @property
    def native_value(self) -> float | None:
        return self._attr_native_value

    async def async_set_native_value(self, value: float) -> None:
        self._attr_native_value = value


number_module.NumberEntity = MockNumberEntity
number_module.NumberEntityDescription = MockEntityDescription
number_module.NumberMode = types.SimpleNamespace(
    AUTO="auto", BOX="box", SLIDER="slider"
)

# Notify module
notify_module = sys.modules["homeassistant.components.notify"]


class MockNotifyEntity(MockEntity):
    async def async_send_message(self, message: str, title: str | None = None) -> None:
        pass


notify_module.NotifyEntity = MockNotifyEntity
notify_module.NotifyEntityFeature = types.SimpleNamespace(
    TITLE=1,
)

# Diagnostics module
diag_module = sys.modules["homeassistant.components.diagnostics"]


def mock_async_redact_data(data: dict[str, Any], to_redact: Any) -> dict[str, Any]:
    redacted = dict(data)
    for k in data:
        if k in to_redact:
            redacted[k] = "**REDACTED**"
    return redacted


diag_module.async_redact_data = mock_async_redact_data

# Device Registry and Entity Registry
dr_module = sys.modules["homeassistant.helpers.device_registry"]


class MockDeviceInfo(dict):
    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        for k, v in kwargs.items():
            setattr(self, k, v)


dr_module.DeviceInfo = MockDeviceInfo
mock_dev_reg = MagicMock()
mock_dev_reg.devices = {}
mock_dev_entry = MagicMock()
mock_dev_entry.id = "dev_123"
mock_dev_entry.name = "Hermes Agent"
mock_dev_entry.identifiers = {("hermes_agent", "test_hermes_entry")}
mock_dev_entry.manufacturer = "Nous Research"
mock_dev_entry.model = "Hermes Agent"
mock_dev_entry.sw_version = "1.0.0-dev0"
mock_dev_entry.configuration_url = "http://192.0.2.10:8642"
dr_module.async_get = MagicMock(return_value=mock_dev_reg)
dr_module.async_entries_for_config_entry = MagicMock(return_value=[mock_dev_entry])

er_module = sys.modules["homeassistant.helpers.entity_registry"]
mock_ent_reg = MagicMock()
mock_ent_entry = MagicMock()
mock_ent_entry.entity_id = "sensor.hermes_agent_gateway_latency"
mock_ent_entry.domain = "sensor"
mock_ent_entry.platform = "hermes_agent"
mock_ent_entry.unique_id = "test_hermes_entry_latency_ms"
mock_ent_entry.disabled = False
mock_ent_entry.disabled_by = None
mock_ent_entry.entity_category = None
mock_ent_entry.original_name = "Gateway Latency"
mock_ent_entry.device_class = None
er_module.async_get = MagicMock(return_value=mock_ent_reg)
er_module.async_entries_for_config_entry = MagicMock(return_value=[mock_ent_entry])

# Conversation module
conv_module = sys.modules["homeassistant.components.conversation"]


class MockConversationEntity(MockEntity):
    _attr_supported_features = 1


conv_module.ConversationEntity = MockConversationEntity
conv_module.ConversationEntityFeature = types.SimpleNamespace(CONTROL=1)


@dataclass
class MockConversationInput:
    text: str
    context: Any = None
    conversation_id: str | None = None
    device_id: str | None = None
    language: str = "en"
    agent_id: str | None = None


conv_module.ConversationInput = MockConversationInput


@dataclass
class MockConversationResult:
    response: Any
    conversation_id: str | None = None


conv_module.ConversationResult = MockConversationResult


class MockIntentResponse:
    def __init__(self, language: str = "en") -> None:
        self.language = language
        self.speech: str | None = None
        self.error_code: Any = None
        self.response_type: Any = "action_done"

    def async_set_speech(self, speech: str) -> None:
        self.speech = speech

    def async_set_error(self, code: Any, message: str | None = None) -> None:
        self.response_type = "error"
        self.error_code = code
        if message:
            self.speech = message


conv_module.intent = types.SimpleNamespace(
    IntentResponse=MockIntentResponse,
    IntentResponseErrorCode=types.SimpleNamespace(UNKNOWN="unknown"),
)

cfg_module = sys.modules["homeassistant.config_entries"]
cfg_module.ConfigFlow = MockConfigFlow
cfg_module.OptionsFlow = MockOptionsFlow
cfg_module.OptionsFlowWithReload = MockOptionsFlow
cfg_module.ConfigEntry = MagicMock

tpl_module = sys.modules["homeassistant.helpers.template"]


class MockTemplate:
    def __init__(self, template_str: str, hass: Any = None) -> None:
        self.template_str = template_str
        self.hass = hass

    def async_render(self, parse_result: bool = False) -> str:
        return self.template_str


tpl_module.Template = MockTemplate


@pytest.fixture
def hass() -> MagicMock:
    """Mock Home Assistant core fixture."""
    mock = MagicMock()
    mock.data = {}
    mock.bus = MagicMock()
    mock.bus.async_fire = MagicMock()
    mock.services = MagicMock()
    mock.services.has_service = MagicMock(return_value=False)
    mock.services.async_register = MagicMock()
    mock.services.async_call = AsyncMock()
    mock.config_entries = MagicMock()
    mock.config_entries.async_entries = MagicMock(return_value=[])
    mock.config_entries.async_forward_entry_setups = AsyncMock(return_value=True)
    mock.config_entries.async_unload_platforms = AsyncMock(return_value=True)
    mock.config_entries.async_reload = AsyncMock(return_value=True)

    def mock_update_entry(
        entry: Any, *, options: Any = None, data: Any = None, **kwargs: Any
    ) -> bool:
        if options is not None:
            entry.options = dict(options)
        if data is not None:
            entry.data = dict(data)
        return True

    mock.config_entries.async_update_entry = MagicMock(side_effect=mock_update_entry)
    return mock


@pytest.fixture
def mock_config_entry() -> MagicMock:
    """Mock ConfigEntry."""
    entry = MagicMock()
    entry.entry_id = "test_hermes_entry"
    entry.version = "1.0.0-dev0"
    entry.title = "Hermes Agent"
    entry.domain = "hermes_agent"
    entry.pref_disable_new_entities = False
    entry.pref_disable_polling = False
    entry.data = {
        "api_url": "http://192.0.2.10:8642",
        "api_key": "test_hermes_key",
    }
    entry.options = {
        "chat_model": "hermes-agent",
        "prompt": "You are Hermes.",
        "temperature": 0.7,
        "top_p": 1.0,
        "max_tokens": 2048,
        "ai_task_model": "hermes-agent",
        "ai_task_prompt": "You are Hermes AI.",
        "ai_task_temperature": 0.2,
        "ai_task_max_tokens": 4096,
        "autonomous_execution": True,
        "telemetry": True,
    }
    entry.async_on_unload = MagicMock()
    entry.add_update_listener = MagicMock()
    return entry
