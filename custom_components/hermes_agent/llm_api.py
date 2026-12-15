"""Runtime-guarded LLM Tool API for Hermes Agent (HA 2026.10+)."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.core import callback

from .const import DATA_CLIENT, DATA_COORDINATOR, DOMAIN

if TYPE_CHECKING:
    from homeassistant.core import CALLBACK_TYPE, HomeAssistant

DATA_LLM_UNLOAD = f"{DOMAIN}_llm_unload"
DATA_LLM_REFS = f"{DOMAIN}_llm_refs"
DATA_LLM_LOCK = f"{DOMAIN}_llm_lock"


def _is_supported() -> bool:
    try:
        from homeassistant.helpers import llm
    except ImportError:
        return False
    return hasattr(llm, "ToolResult")


async def async_setup_llm_api(hass: HomeAssistant) -> CALLBACK_TYPE | None:
    """Register ref-counted Hermes Agent LLM API when HA supports ToolResult."""
    if not _is_supported():
        return None
    from homeassistant.helpers import llm

    class _DispatchTaskTool(llm.Tool):
        name = "hermes_dispatch_task"
        description = "Dispatch a prompt or background task to Hermes Agent."
        parameters: Any = vol.Schema({vol.Required("prompt"): str})

        async def async_call(
            self,
            hass: HomeAssistant,
            tool_input: llm.ToolInput,
            llm_context: llm.LLMContext,
        ) -> Any:
            for edata in hass.data.get(DOMAIN, {}).values():
                if isinstance(edata, dict) and DATA_CLIENT in edata:
                    return await edata[DATA_CLIENT].async_start_run(
                        prompt=tool_input.tool_args["prompt"]
                    )
            return {"error": "not_ready"}

    class _FleetStatusTool(llm.Tool):
        name = "hermes_fleet_status"
        description = "Get Hermes Agent daemon health, models, and skill counts."
        parameters: Any = vol.Schema({})

        async def async_call(
            self,
            hass: HomeAssistant,
            tool_input: llm.ToolInput,
            llm_context: llm.LLMContext,
        ) -> Any:
            for edata in hass.data.get(DOMAIN, {}).values():
                if isinstance(edata, dict) and DATA_CLIENT in edata:
                    coord = edata.get(DATA_COORDINATOR)
                    data = getattr(coord, "data", {}) or {}
                    return {
                        "online": bool(getattr(coord, "last_update_success", True)),
                        "models": len(data.get("models", [])),
                        "skills": len(data.get("skills", [])),
                    }
            return {"error": "not_ready"}

    class _HermesAPI(llm.API):
        async def async_get_api_instance(
            self, llm_context: llm.LLMContext
        ) -> llm.APIInstance:
            return llm.APIInstance(
                api=self,
                api_prompt="Tools to query Hermes Agent fleet status and dispatch tasks.",
                llm_context=llm_context,
                tools=[_DispatchTaskTool(), _FleetStatusTool()],
            )

    lock = hass.data.setdefault(DATA_LLM_LOCK, asyncio.Lock())
    async with lock:
        refs = hass.data.get(DATA_LLM_REFS, 0)
        if refs == 0:
            hass.data[DATA_LLM_UNLOAD] = llm.async_register_api(
                hass, _HermesAPI(hass=hass, id=DOMAIN, name="Hermes Agent")
            )
        hass.data[DATA_LLM_REFS] = refs + 1

    @callback
    def _async_release() -> None:
        remaining = max(0, hass.data.get(DATA_LLM_REFS, 1) - 1)
        hass.data[DATA_LLM_REFS] = remaining
        if (
            remaining == 0
            and (unload := hass.data.pop(DATA_LLM_UNLOAD, None)) is not None
        ):
            unload()

    return _async_release
