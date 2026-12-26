"""Tests for Hermes Agent coordinator fields and fleet event bridge."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.hermes_agent.const import (
    CONF_API_KEY,
    CONF_API_URL,
    CONF_ENABLE_FLEET_EVENT_BRIDGE,
    CONF_FLEET_EVENT_BRIDGE_DOMAINS,
    CONF_PLUGIN_API_URL,
)
from custom_components.hermes_agent.coordinator import HermesAgentDataUpdateCoordinator
from custom_components.hermes_agent.fleet_event_bridge import (
    async_setup_fleet_event_bridge,
)


class _FakeResp:
    status = 200

    async def __aenter__(self) -> _FakeResp:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None


@pytest.mark.asyncio
async def test_coordinator_preserves_autopilot_and_pending_approvals() -> None:
    """Coordinator exposes last_autopilot_decision and pending_approvals from detailed health."""
    client = MagicMock()
    client.async_check_health = AsyncMock(return_value={"reachable": True, "status": "ok"})
    client.async_get_models = AsyncMock(return_value=["hermes-agent"])
    client.async_get_health_detailed = AsyncMock(
        return_value={
            "last_autopilot_decision": {"action": "dim_lights", "room": "living"},
            "pending_approvals": [{"id": "appr_1", "source": "paseo"}],
        }
    )
    client.async_get_sessions = AsyncMock(return_value=[])
    client.async_get_jobs = AsyncMock(return_value=[])
    client.async_get_skills = AsyncMock(return_value=[])
    client.async_get_toolsets = AsyncMock(return_value=[])
    client.async_get_capabilities = AsyncMock(return_value={})
    client.async_get_model_options = AsyncMock(return_value={})

    coord = HermesAgentDataUpdateCoordinator(MagicMock(), client)
    data = await coord._async_update_data()
    assert data["last_autopilot_decision"] == {"action": "dim_lights", "room": "living"}
    assert data["pending_approvals"] == [{"id": "appr_1", "source": "paseo"}]


@pytest.mark.asyncio
async def test_fleet_event_bridge_forwards_dedups_and_cleans_up() -> None:
    """Bridge forwards agy_headless and paseo events, deduplicates bursts, and unsubscribes."""
    listeners: dict[str, object] = {}
    unsub_calls = 0

    def _listen(ev: str, cb: object) -> object:
        listeners[ev] = cb

        def _unsub() -> None:
            nonlocal unsub_calls
            unsub_calls += 1

        return _unsub

    tasks = []
    hass = MagicMock()
    hass.bus.async_listen = _listen
    hass.async_create_task = lambda coro: tasks.append(coro)

    posted: list[tuple[str, dict]] = []

    def _post(url: str, json: dict, headers: dict, timeout: object) -> _FakeResp:
        posted.append((url, json))
        return _FakeResp()

    session = MagicMock()
    session.post = _post

    entry = SimpleNamespace(
        data={CONF_API_URL: "http://hermes:8642", CONF_API_KEY: "tok"},
        options={
            CONF_ENABLE_FLEET_EVENT_BRIDGE: True,
            CONF_FLEET_EVENT_BRIDGE_DOMAINS: "agy_headless,paseo",
            CONF_PLUGIN_API_URL: "http://hermes:9119",
        },
    )

    cleanup = async_setup_fleet_event_bridge(hass, entry, session)  # type: ignore[arg-type]
    assert "paseo_permission_requested" in listeners
    assert "agy_headless_approval_required" in listeners

    ev = SimpleNamespace(event_type="paseo_permission_requested", data={"request_id": "r1"})
    listeners["paseo_permission_requested"](ev)  # type: ignore[operator]
    listeners["paseo_permission_requested"](ev)  # duplicate within TTL  # type: ignore[operator]
    assert len(tasks) == 1
    await tasks[0]
    assert posted[0][0] == "http://hermes:9119/api/plugins/faserf-agy-suite/webhooks/ha"
    assert posted[0][1]["event_type"] == "paseo_permission_requested"
    assert posted[0][1]["request_id"] == "r1"

    cleanup()
    assert unsub_calls == len(listeners)


def test_fleet_event_bridge_respects_disabled_flag() -> None:
    """When enable_fleet_event_bridge=False, no listeners are registered."""
    hass = MagicMock()
    entry = SimpleNamespace(
        data={CONF_API_URL: "http://hermes:8642"},
        options={CONF_ENABLE_FLEET_EVENT_BRIDGE: False},
    )
    cleanup = async_setup_fleet_event_bridge(hass, entry, MagicMock())  # type: ignore[arg-type]
    hass.bus.async_listen.assert_not_called()
    cleanup()
