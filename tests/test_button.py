"""Test Hermes Agent button platform."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.hermes_agent.button import (
    HermesAgentHealthCheckButton,
    HermesAgentRefreshButton,
    HermesAgentUndoLastActionButton,
    async_setup_entry,
)
from custom_components.hermes_agent.const import (
    DATA_AUTOPILOT_SENSOR,
    DATA_LAST_AUTOPILOT_ACTION,
    DOMAIN,
    EVENT_AUTOPILOT_UNDO,
)


@pytest.mark.asyncio
async def test_button_setup_entry(hass, mock_config_entry):
    """Test button platform setup."""
    mock_add = MagicMock()
    mock_coord = MagicMock()
    mock_client = MagicMock()

    hass.data[DOMAIN] = {
        mock_config_entry.entry_id: {
            "coordinator": mock_coord,
            "client": mock_client,
        }
    }

    await async_setup_entry(hass, mock_config_entry, mock_add)
    assert mock_add.called
    entities = mock_add.call_args[0][0]
    assert len(entities) == 3


@pytest.mark.asyncio
async def test_button_press_actions(hass, mock_config_entry):
    """Test pressing refresh and health check buttons."""
    mock_coord = MagicMock()
    mock_coord.async_refresh = AsyncMock()
    mock_coord.data = {"version": "1.0.0"}

    mock_client = MagicMock()
    mock_client.async_get_health_detailed = AsyncMock()

    btn_refresh = HermesAgentRefreshButton(mock_coord, mock_client, mock_config_entry)
    await btn_refresh.async_press()
    assert mock_coord.async_refresh.called

    btn_health = HermesAgentHealthCheckButton(
        mock_coord, mock_client, mock_config_entry
    )
    await btn_health.async_press()
    assert mock_client.async_get_health_detailed.called


@pytest.mark.asyncio
async def test_trigger_job_button(mock_config_entry):
    """Test HermesAgentTriggerJobButton press action."""
    from custom_components.hermes_agent.button import HermesAgentTriggerJobButton

    mock_coord = MagicMock()
    mock_coord.async_request_refresh = AsyncMock()
    mock_coord.data = {"version": "1.0.0"}

    mock_client = MagicMock()
    mock_client.async_run_job = AsyncMock()

    btn_job = HermesAgentTriggerJobButton(
        mock_coord, mock_client, mock_config_entry, "job_sync_1", {"name": "Sync Job"}
    )
    await btn_job.async_press()
    mock_client.async_run_job.assert_called_once_with("job_sync_1")
    assert mock_coord.async_request_refresh.called


@pytest.mark.asyncio
async def test_undo_last_action_button(hass, mock_config_entry):
    """Test pressing undo last action button fires event, calls client, and updates sensor."""
    mock_coord = MagicMock()
    mock_coord.data = {"version": "1.0.0"}
    mock_client = MagicMock()
    mock_client.async_undo_autopilot_action = AsyncMock(return_value={"ok": True})
    mock_sensor = MagicMock()

    hass.data[DOMAIN] = {
        mock_config_entry.entry_id: {
            DATA_LAST_AUTOPILOT_ACTION: {"action_id": "act-99", "domain": "lighting"},
            DATA_AUTOPILOT_SENSOR: mock_sensor,
        }
    }

    btn_undo = HermesAgentUndoLastActionButton(
        mock_coord, mock_client, mock_config_entry
    )
    btn_undo.hass = hass
    await btn_undo.async_press()

    mock_client.async_undo_autopilot_action.assert_awaited_once_with(action_id="act-99")
    hass.bus.async_fire.assert_called_once_with(
        EVENT_AUTOPILOT_UNDO,
        {
            "entry_id": mock_config_entry.entry_id,
            "action_id": "act-99",
            "domain": "lighting",
        },
    )
    mock_sensor.record_decision.assert_called_once()
