"""Test Hermes Agent number platform."""

from unittest.mock import MagicMock

import pytest

from custom_components.hermes_agent.const import (
    CONF_MANUAL_OVERRIDE_COOLDOWN,
    DOMAIN,
)
from custom_components.hermes_agent.number import (
    HermesAgentManualOverrideCooldownNumber,
    async_setup_entry,
)


@pytest.mark.asyncio
async def test_number_setup_entry(hass, mock_config_entry):
    """Test number platform setup."""
    mock_add = MagicMock()
    mock_coord = MagicMock()
    mock_coord.data = {"version": "1.0.0"}

    hass.data[DOMAIN] = {
        mock_config_entry.entry_id: {
            "coordinator": mock_coord,
        }
    }

    await async_setup_entry(hass, mock_config_entry, mock_add)
    assert mock_add.called
    entities = mock_add.call_args[0][0]
    assert len(entities) == 1
    assert isinstance(entities[0], HermesAgentManualOverrideCooldownNumber)
    assert entities[0].native_value == 60.0


@pytest.mark.asyncio
async def test_manual_override_cooldown_set_and_clamp(hass, mock_config_entry):
    """Test updating manual override cooldown in minutes with clamping."""
    mock_coord = MagicMock()
    mock_coord.data = {"version": "1.0.0"}

    num = HermesAgentManualOverrideCooldownNumber(mock_coord, mock_config_entry)
    num.hass = hass
    assert num.native_value == 60.0

    await num.async_set_native_value(45.0)
    assert mock_config_entry.options[CONF_MANUAL_OVERRIDE_COOLDOWN] == 45
    assert num.native_value == 45.0

    await num.async_set_native_value(999.0)
    assert mock_config_entry.options[CONF_MANUAL_OVERRIDE_COOLDOWN] == 240

    await num.async_set_native_value(-10.0)
    assert mock_config_entry.options[CONF_MANUAL_OVERRIDE_COOLDOWN] == 0
