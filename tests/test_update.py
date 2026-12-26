"""Regression tests for non-blocking Hermes Agent self-update platform setup."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.hermes_agent.self_update_base import (
    FaserFIntegrationSelfUpdateEntity,
    _register_self_update_entity,
)


@pytest.mark.asyncio
async def test_self_update_entity_non_blocking_when_hass_running(tmp_path) -> None:
    """async_added_to_hass schedules refresh via async_create_task instead of blocking."""
    hass = MagicMock()
    hass.is_running = True
    hass.config.path = lambda *parts: str(tmp_path.joinpath(*parts))
    created_coros: list = []
    mock_task = MagicMock()
    mock_task.done.return_value = False

    def _create_task(coro):
        created_coros.append(coro)
        return mock_task

    hass.async_create_task = _create_task
    entry = SimpleNamespace(domain="hermes_agent", options={})
    manifest = {
        "domain": "hermes_agent",
        "name": "Hermes Agent",
        "version": "0.22.2",
        "issue_tracker": "https://github.com/FaserF/ha-hermes-agent/issues",
    }

    entity = FaserFIntegrationSelfUpdateEntity(
        hass, entry, owner_repo="FaserF/ha-hermes-agent", manifest=manifest
    )
    entity.async_update = AsyncMock()
    entity.async_write_ha_state = MagicMock()

    with patch(
        "custom_components.hermes_agent.self_update_base.async_track_time_interval",
        return_value=MagicMock(),
    ):
        await entity.async_added_to_hass()

    entity.async_update.assert_not_awaited()
    assert len(created_coros) == 1
    assert entity._refresh_task is mock_task

    # Ensure cleanup cancels in-flight refresh task
    await entity.async_will_remove_from_hass()
    mock_task.cancel.assert_called_once()
    assert entity._refresh_task is None

    # Close unawaited coroutine cleanly to avoid RuntimeWarning
    for coro in created_coros:
        if asyncio.iscoroutine(coro):
            coro.close()


def test_register_self_update_clears_flag_on_unload(tmp_path) -> None:
    """Unload callback clears hass.data flag so reload re-registers entity."""
    hass = MagicMock()
    hass.data = {}
    hass.config.path = lambda *parts: str(tmp_path.joinpath(*parts))
    unload_callbacks = []
    entry = SimpleNamespace(
        domain="hermes_agent",
        options={},
        async_on_unload=unload_callbacks.append,
    )
    manifest = {
        "domain": "hermes_agent",
        "name": "Hermes Agent",
        "version": "0.22.2",
    }
    added = []

    with (
        patch(
            "custom_components.hermes_agent.self_update_base._should_suppress_self_update",
            return_value=False,
        ),
        patch(
            "custom_components.hermes_agent.self_update_base._remove_stale_self_update_entity"
        ),
    ):
        assert (
            _register_self_update_entity(
                hass,
                entry,
                added.extend,
                domain="hermes_agent",
                owner_repo="FaserF/ha-hermes-agent",
                component_dir=tmp_path,
                manifest=manifest,
            )
            is True
        )
        assert hass.data.get("hermes_agent_self_update_added") is True
        assert len(unload_callbacks) == 1
        assert unload_callbacks[0].__name__ == "_clear_self_update_flag"

        unload_callbacks[0]()
        assert "hermes_agent_self_update_added" not in hass.data
