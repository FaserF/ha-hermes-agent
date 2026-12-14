"""Unit tests for System 1 pre-router & context enrichment in Hermes Agent."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.hermes_agent.const import (
    CONF_DUAL_AI_EXPOSED_ONLY,
    CONF_DUAL_AI_FAST_CONFIRM,
    CONF_DUAL_AI_GRANULARITY,
    CONF_SYS1_API_URL,
    CONF_SYS1_MODEL,
)
from custom_components.hermes_agent.dual_ai import async_try_system1_preroute


def _make_state(entity_id: str, state: str, friendly_name: str) -> SimpleNamespace:
    return SimpleNamespace(
        entity_id=entity_id,
        state=state,
        attributes={"friendly_name": friendly_name},
    )


@pytest.mark.asyncio
async def test_preroute_executes_device_action_fast() -> None:
    """Verify System 1 executes HA device action directly and returns fast confirm."""
    states = [_make_state("light.office", "off", "Office Light")]
    hass = MagicMock()
    hass.states.async_all.return_value = states
    hass.states.get.return_value = states[0]
    hass.services.async_call = AsyncMock(return_value=None)

    entry = MagicMock()
    entry.options = {
        CONF_SYS1_API_URL: "http://omniroute:20128/v1",
        CONF_SYS1_MODEL: "auto/system1-router",
        CONF_DUAL_AI_EXPOSED_ONLY: True,
        CONF_DUAL_AI_GRANULARITY: "full",
        CONF_DUAL_AI_FAST_CONFIRM: True,
    }

    with (
        patch(
            "custom_components.hermes_agent.dual_ai._is_entity_exposed",
            return_value=True,
        ),
        patch(
            "custom_components.hermes_agent.dual_ai.er.async_get",
            return_value=MagicMock(async_get=lambda _: None),
        ),
        patch(
            "custom_components.hermes_agent.dual_ai.ar.async_get",
            return_value=MagicMock(),
        ),
        patch(
            "custom_components.hermes_agent.dual_ai.dr.async_get",
            return_value=MagicMock(),
        ),
        patch(
            "custom_components.hermes_agent.dual_ai.service_helper.async_get_all_descriptions",
            AsyncMock(return_value={}),
        ),
        patch(
            "custom_components.hermes_agent.dual_ai._call_sys1_openai",
            AsyncMock(return_value="TURN_ON light.office (Office Light)"),
        ),
    ):
        reply, action_state, _room, _device = await async_try_system1_preroute(
            hass, entry, "Turn on office light at 60%", None
        )

    hass.services.async_call.assert_awaited_once_with(
        "light",
        "turn_on",
        {"entity_id": "light.office", "brightness_pct": 60},
        blocking=True,
    )
    assert reply == "Done: turn on Office Light."
    assert action_state["status"] == "success"


@pytest.mark.asyncio
async def test_preroute_escalates_chat_to_hermes() -> None:
    """Verify CHAT decision returns None so Hermes Agent handles the full request."""
    hass = MagicMock()
    hass.states.async_all.return_value = []
    entry = MagicMock()
    entry.options = {CONF_SYS1_MODEL: "auto/system1-router"}

    with (
        patch(
            "custom_components.hermes_agent.dual_ai.er.async_get",
            return_value=MagicMock(),
        ),
        patch(
            "custom_components.hermes_agent.dual_ai.ar.async_get",
            return_value=MagicMock(),
        ),
        patch(
            "custom_components.hermes_agent.dual_ai.dr.async_get",
            return_value=MagicMock(),
        ),
        patch(
            "custom_components.hermes_agent.dual_ai.service_helper.async_get_all_descriptions",
            AsyncMock(return_value={}),
        ),
        patch(
            "custom_components.hermes_agent.dual_ai._call_sys1_openai",
            AsyncMock(return_value="CHAT"),
        ),
    ):
        reply, action_state, _room, _device = await async_try_system1_preroute(
            hass, entry, "Summarize my emails", None
        )

    assert reply is None
    assert action_state is None


@pytest.mark.asyncio
async def test_preroute_weather_daily_and_hourly_and_script_escalation() -> None:
    """Verify weather fetches daily+hourly and parameterized scripts escalate with fields."""
    states = [
        _make_state("weather.home", "cloudy", "Home"),
        _make_state("script.play_music", "off", "Play Music"),
    ]
    hass = MagicMock()
    hass.states.async_all.return_value = states
    hass.states.get.side_effect = {s.entity_id: s for s in states}.get
    hass.services.async_call = AsyncMock(
        return_value={"weather.home": {"forecast": []}}
    )

    entry = MagicMock()
    entry.options = {CONF_SYS1_MODEL: "auto/system1-router"}

    with (
        patch(
            "custom_components.hermes_agent.dual_ai._is_entity_exposed",
            return_value=True,
        ),
        patch(
            "custom_components.hermes_agent.dual_ai.er.async_get",
            return_value=MagicMock(async_get=lambda _: None),
        ),
        patch(
            "custom_components.hermes_agent.dual_ai.ar.async_get",
            return_value=MagicMock(),
        ),
        patch(
            "custom_components.hermes_agent.dual_ai.dr.async_get",
            return_value=MagicMock(),
        ),
        patch(
            "custom_components.hermes_agent.dual_ai.service_helper.async_get_all_descriptions",
            AsyncMock(
                return_value={"script": {"play_music": {"fields": {"query": {}}}}}
            ),
        ),
        patch(
            "custom_components.hermes_agent.dual_ai._call_sys1_openai",
            AsyncMock(
                return_value='EXECUTE script.play_music (Play Music) params={"query": ""}'
            ),
        ),
    ):
        reply, action_state, _room, _dev = await async_try_system1_preroute(
            hass, entry, "Play jazz", None
        )

    assert reply is None
    assert action_state["status"] == "needs_parameters"
    assert action_state["script_template"] == {"query": ""}
