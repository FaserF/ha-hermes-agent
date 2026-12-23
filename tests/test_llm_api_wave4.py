"""Wave 4 behavioral tests for Hermes Agent LLM API tool execution."""

from __future__ import annotations

import sys
import types
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.hermes_agent import const, llm_api


@pytest.mark.asyncio
async def test_llm_api_tools_and_ref_counting(monkeypatch) -> None:
    registered = {}

    class _Tool:
        pass

    class _API:
        def __init__(self, hass, id, name) -> None:
            self.hass = hass
            self.id = id
            self.name = name

    class _APIInstance:
        def __init__(self, api, api_prompt, llm_context, tools) -> None:
            self.api = api
            self.api_prompt = api_prompt
            self.llm_context = llm_context
            self.tools = tools

    llm_mod = types.ModuleType("homeassistant.helpers.llm")
    llm_mod.ToolResult = object
    llm_mod.Tool = _Tool
    llm_mod.API = _API
    llm_mod.APIInstance = _APIInstance
    llm_mod.ToolInput = MagicMock
    llm_mod.LLMContext = MagicMock

    def _register(hass, api_obj):
        registered["api"] = api_obj
        return lambda: registered.setdefault("unloaded", True)

    llm_mod.async_register_api = _register
    monkeypatch.setitem(sys.modules, "homeassistant.helpers.llm", llm_mod)
    monkeypatch.setattr(
        sys.modules["homeassistant.helpers"], "llm", llm_mod, raising=False
    )

    client = MagicMock()
    client.async_start_run = AsyncMock(return_value={"run_id": "r1"})
    coord = MagicMock(
        last_update_success=True, data={"models": ["m1"], "skills": ["s1", "s2"]}
    )
    hass = MagicMock()
    hass.data = {
        const.DOMAIN: {"e1": {const.DATA_CLIENT: client, const.DATA_COORDINATOR: coord}}
    }

    rel1 = await llm_api.async_setup_llm_api(hass)
    rel2 = await llm_api.async_setup_llm_api(hass)
    assert rel1 is not None and rel2 is not None
    assert hass.data[llm_api.DATA_LLM_REFS] == 2

    inst = await registered["api"].async_get_api_instance(MagicMock())
    dispatch_tool, status_tool = inst.tools
    res = await dispatch_tool.async_call(
        hass, MagicMock(tool_args={"prompt": "ping"}), MagicMock()
    )
    assert res == {"run_id": "r1"}
    status = await status_tool.async_call(hass, MagicMock(tool_args={}), MagicMock())
    assert status == {"online": True, "models": 1, "skills": 2}

    rel1()
    assert "unloaded" not in registered
    rel2()
    assert registered.get("unloaded") is True
