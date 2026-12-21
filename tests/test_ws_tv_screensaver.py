"""Tests for TV screensaver & Hub bridge WebSocket commands."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.hermes_agent.ws_api import async_setup_ws_api
from custom_components.hermes_agent.ws_hub_bridge import (
    DEFAULT_TV_SETTINGS,
    FALLBACK_WALLPAPERS,
    async_get_tv_screensaver_payload,
    async_load_tv_settings,
    async_save_tv_settings,
    sanitize_tv_settings,
)


def test_sanitize_tv_settings_clamps_and_merges() -> None:
    """Ensure intervals and dimming are clamped and booleans normalized."""
    out = sanitize_tv_settings(
        {
            "interval_seconds": 5,
            "dim_percent": 99,
            "ken_burns": False,
            "show_seconds": 1,
            "custom_url": "  https://example.com/bg.jpg  ",
            "unknown_key": "ignored",
        }
    )
    assert out["interval_seconds"] == 15
    assert out["dim_percent"] == 85
    assert out["ken_burns"] is False
    assert out["show_seconds"] is True
    assert out["custom_url"] == "https://example.com/bg.jpg"
    assert "unknown_key" not in out


@pytest.mark.asyncio
async def test_tv_settings_load_and_save() -> None:
    """Verify Store round-trip for TV screensaver settings."""
    saved_data: dict[str, object] = {}

    class FakeStore:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def async_load(self):
            return dict(saved_data) if saved_data else None

        async def async_save(self, data):
            saved_data.clear()
            saved_data.update(data)

    hass = MagicMock()
    hass.data = {}
    with patch("custom_components.hermes_agent.ws_hub_bridge.Store", FakeStore):
        initial = await async_load_tv_settings(hass)
        assert initial == DEFAULT_TV_SETTINGS

        updated = await async_save_tv_settings(
            hass, {"interval_seconds": 120, "show_seconds": True}
        )
        assert updated["interval_seconds"] == 120
        assert updated["show_seconds"] is True

        reloaded = await async_load_tv_settings(hass)
        assert reloaded["interval_seconds"] == 120
        assert reloaded["show_seconds"] is True


@pytest.mark.asyncio
async def test_tv_screensaver_fallback_when_hub_offline() -> None:
    """When Jarvis Hub is unreachable, return curated 4K fallback wallpapers."""
    hass = MagicMock()
    hass.data = {}
    with (
        patch(
            "custom_components.hermes_agent.ws_hub_bridge.async_load_tv_settings",
            AsyncMock(return_value=dict(DEFAULT_TV_SETTINGS)),
        ),
        patch(
            "custom_components.hermes_agent.ws_hub_bridge.async_hub_request",
            AsyncMock(return_value={"ok": False, "fallback": True, "error": "timeout"}),
        ),
    ):
        payload = await async_get_tv_screensaver_payload(hass, None)
        assert payload["ok"] is True
        assert payload["fallback"] is True
        assert len(payload["wallpapers"]) == len(FALLBACK_WALLPAPERS)
        assert payload["settings"] == DEFAULT_TV_SETTINGS
        assert payload["insights"]


def test_ws_api_registers_new_commands() -> None:
    """Verify all new TV and Hub bridge commands are registered."""
    hass = MagicMock()
    hass.data = {}
    registered: list[str] = []

    def fake_register(_hass, handler) -> None:
        schema = getattr(handler, "_ws_schema", None)
        if schema is not None:
            registered.append(str(schema))

    with (
        patch(
            "homeassistant.components.websocket_api.websocket_command",
            side_effect=lambda _schema: (lambda fn: fn),
        ),
        patch(
            "homeassistant.components.websocket_api.require_admin",
            side_effect=lambda fn: fn,
        ),
        patch(
            "homeassistant.components.websocket_api.async_response",
            side_effect=lambda fn: fn,
        ),
        patch(
            "homeassistant.components.websocket_api.async_register_command",
            side_effect=lambda _h, fn: registered.append(getattr(fn, "__name__", "")),
        ),
    ):
        async_setup_ws_api(hass)

    expected = {
        "ws_snapshot",
        "ws_run_prompt",
        "ws_job_action",
        "ws_job_crud",
        "ws_omniroute_briefing",
        "ws_tv_screensaver",
        "ws_tv_screensaver_settings",
        "ws_fleet_status",
        "ws_fleet_action",
        "ws_queue_and_topology",
        "ws_device_remote",
        "ws_voice_status",
        "ws_voice_action",
    }
    assert expected.issubset(set(registered))
