"""Tests for hermes_agent.run_script and extended start_run delivery."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.hermes_agent.client import HermesAgentClient, HermesAgentError
from custom_components.hermes_agent.const import (
    DOMAIN,
    SERVICE_RUN_SCRIPT,
    SERVICE_START_RUN,
)
from custom_components.hermes_agent.services import async_setup_services


@pytest.mark.asyncio
async def test_client_run_script_posts_to_ha_exec():
    mock_resp = AsyncMock()
    mock_resp.status = 200
    mock_resp.json = AsyncMock(
        return_value={"exec_id": "abc", "status": "completed", "exit_code": 0}
    )
    mock_resp.__aenter__ = AsyncMock(return_value=mock_resp)
    mock_resp.__aexit__ = AsyncMock(return_value=False)

    mock_session = MagicMock()
    mock_session.post = MagicMock(return_value=mock_resp)

    client = HermesAgentClient(
        mock_session, "https://hermes.tailnet.fabiseitz.de", api_key="k"
    )
    res = await client.async_run_script(
        "hermes_script", "cloud_pool_guard.py", deliver="telegram"
    )
    assert res["exit_code"] == 0
    call_kwargs = mock_session.post.call_args
    assert call_kwargs.args[0] == "https://hermes.tailnet.fabiseitz.de/api/ha/exec"
    assert call_kwargs.kwargs["json"]["target"] == "cloud_pool_guard.py"
    assert call_kwargs.kwargs["json"]["deliver"] == "telegram"


@pytest.mark.asyncio
async def test_client_run_script_raises_on_403():
    mock_resp = AsyncMock()
    mock_resp.status = 403
    mock_resp.text = AsyncMock(return_value="forbidden_target")
    mock_resp.__aenter__ = AsyncMock(return_value=mock_resp)
    mock_resp.__aexit__ = AsyncMock(return_value=False)

    mock_session = MagicMock()
    mock_session.post = MagicMock(return_value=mock_resp)

    client = HermesAgentClient(
        mock_session, "https://hermes.tailnet.fabiseitz.de", api_key="k"
    )
    with pytest.raises(HermesAgentError):
        await client.async_run_script("hermes_script", "evil.py")


@pytest.mark.asyncio
async def test_services_register_run_script_and_start_run_deliver():
    hass = MagicMock()
    services = {}

    def register(domain, name, handler, schema=None, supports_response=None):
        services[(domain, name)] = handler

    hass.services.has_service = MagicMock(side_effect=lambda d, n: (d, n) in services)
    hass.services.async_register = MagicMock(side_effect=register)

    client = MagicMock(spec=HermesAgentClient)
    client.async_run_script = AsyncMock(
        return_value={"status": "completed", "exit_code": 0}
    )
    client.async_start_run = AsyncMock(return_value={"id": "run_1", "status": "queued"})

    entry = MagicMock()
    entry.entry_id = "e1"
    entry.options = {}
    hass.data = {DOMAIN: {"e1": {"client": client, "coordinator": MagicMock()}}}
    hass.config_entries.async_entries = MagicMock(return_value=[entry])

    async_setup_services(hass)
    assert (DOMAIN, SERVICE_RUN_SCRIPT) in services

    call = MagicMock()
    call.data = {"mode": "systemd_unit", "target": "jarvis-synthetic-probes.service"}
    res = await services[(DOMAIN, SERVICE_RUN_SCRIPT)](call)
    assert res["exit_code"] == 0
    client.async_run_script.assert_awaited_once()

    call2 = MagicMock()
    call2.data = {
        "input": "Check health",
        "deliver": "telegram:649657901",
        "thread_id": "305748",
    }
    res2 = await services[(DOMAIN, SERVICE_START_RUN)](call2)
    assert res2["run_id"] == "run_1"
    assert client.async_start_run.call_args.kwargs["deliver"] == "telegram:649657901"
