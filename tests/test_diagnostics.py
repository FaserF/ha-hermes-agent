"""Test Hermes Agent diagnostics."""

from unittest.mock import MagicMock

import pytest

from custom_components.hermes_agent.const import DOMAIN
from custom_components.hermes_agent.diagnostics import (
    ISSUE_KEYS_TO_REDACT,
    TO_REDACT,
    async_get_config_entry_diagnostics,
)


def test_diagnostics_issue_keys_to_redact():
    """Verify HA 2026.12+ ISSUE_KEYS_TO_REDACT covers sensitive keys."""
    for key in ("host", "ip", "mac", "token", "api_key", "password", "secret", "email"):
        assert key in ISSUE_KEYS_TO_REDACT
        assert key in TO_REDACT


@pytest.mark.asyncio
async def test_diagnostics_redaction(hass, mock_config_entry):
    """Test diagnostics redacts sensitive keys."""
    mock_coord = MagicMock()
    mock_coord.last_update_success = True
    mock_coord.data = {
        "status": "ok",
        "models": ["hermes-agent"],
    }

    mock_client = MagicMock()
    mock_client.v1_url = "http://192.0.2.10:8642/v1"
    mock_client.root_url = "http://192.0.2.10:8642"
    mock_client._api_key = "secret_key"

    hass.data[DOMAIN] = {
        mock_config_entry.entry_id: {
            "coordinator": mock_coord,
            "client": mock_client,
        }
    }

    diag = await async_get_config_entry_diagnostics(hass, mock_config_entry)

    assert "entry" in diag
    assert diag["entry"]["data"]["api_key"] == "**REDACTED**"
    assert diag["entry"]["data"]["api_url"] == "**REDACTED**"
    assert diag["client"]["v1_url"] == "**REDACTED**"
    assert diag["client"]["root_url"] == "**REDACTED**"
    assert diag["client"]["has_api_key"] is True
    assert diag["coordinator"]["models_count"] == 1
    assert len(diag["devices"]) >= 1
    assert len(diag["entities"]) >= 1


@pytest.mark.asyncio
async def test_diagnostics_redacts_coordinator_and_sys1_secrets(hass, mock_config_entry):
    """Test diagnostics redacts sensitive keys inside coordinator data and options."""
    mock_coord = MagicMock()
    mock_coord.last_update_success = True
    mock_coord.data = {
        "status": "ok",
        "models": ["hermes-agent"],
        "api_url": "http://192.0.2.55:8642",
        "sys1_api_key": "sk-test-secret",
    }
    hass.data[DOMAIN] = {
        mock_config_entry.entry_id: {
            "coordinator": mock_coord,
            "client": None,
        }
    }

    diag = await async_get_config_entry_diagnostics(hass, mock_config_entry)
    assert diag["coordinator"]["data"]["api_url"] == "**REDACTED**"
    assert diag["coordinator"]["data"]["sys1_api_key"] == "**REDACTED**"
    assert diag["coordinator"]["data"]["status"] == "ok"
