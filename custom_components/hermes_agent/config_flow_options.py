"""Options flow handler for Hermes Agent integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import aiohttp_client, llm
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TemplateSelector,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .client import HermesAgentClient
from .config_flow_base import BaseOptionsFlow
from .const import (
    CONF_AI_TASK_MAX_TOKENS,
    CONF_AI_TASK_MODEL,
    CONF_AI_TASK_PROMPT,
    CONF_AI_TASK_TEMPERATURE,
    CONF_API_KEY,
    CONF_API_URL,
    CONF_CHAT_MODEL,
    CONF_DUAL_AI_ENABLED,
    CONF_DUAL_AI_EXPOSED_ONLY,
    CONF_DUAL_AI_FAST_CONFIRM,
    CONF_DUAL_AI_GRANULARITY,
    CONF_DUAL_AI_MAX_CHOICES,
    CONF_ENABLE_FLEET_EVENT_BRIDGE,
    CONF_FLEET_EVENT_BRIDGE_DOMAINS,
    CONF_LLM_HASS_API,
    CONF_MAX_TOKENS,
    CONF_PLUGIN_API_URL,
    CONF_PROMPT,
    CONF_SCAN_INTERVAL,
    CONF_SYS1_API_KEY,
    CONF_SYS1_API_URL,
    CONF_SYS1_MAX_TOKENS,
    CONF_SYS1_MODEL,
    CONF_SYS1_PROMPT,
    CONF_SYS1_TEMPERATURE,
    CONF_SYS1_TIMEOUT,
    CONF_TEMPERATURE,
    CONF_TOP_P,
    DEFAULT_AI_TASK_MAX_TOKENS,
    DEFAULT_AI_TASK_MODEL,
    DEFAULT_AI_TASK_PROMPT,
    DEFAULT_AI_TASK_TEMPERATURE,
    DEFAULT_CHAT_MODEL,
    DEFAULT_DUAL_AI_ENABLED,
    DEFAULT_DUAL_AI_EXPOSED_ONLY,
    DEFAULT_DUAL_AI_FAST_CONFIRM,
    DEFAULT_DUAL_AI_GRANULARITY,
    DEFAULT_DUAL_AI_MAX_CHOICES,
    DEFAULT_ENABLE_FLEET_EVENT_BRIDGE,
    DEFAULT_FLEET_EVENT_BRIDGE_DOMAINS,
    DEFAULT_MAX_TOKENS,
    DEFAULT_PLUGIN_API_URL,
    DEFAULT_PROMPT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SYS1_API_KEY,
    DEFAULT_SYS1_API_URL,
    DEFAULT_SYS1_MAX_TOKENS,
    DEFAULT_SYS1_MODEL,
    DEFAULT_SYS1_PROMPT,
    DEFAULT_SYS1_TEMPERATURE,
    DEFAULT_SYS1_TIMEOUT,
    DEFAULT_TEMPERATURE,
    DEFAULT_TOP_P,
    DOMAIN,
    LOGGER,
)


def build_options_schema(
    entry_options: dict[str, Any],
    model_options: list[SelectOptionDict],
    hass_apis: list[SelectOptionDict],
) -> vol.Schema:
    """Build the voluptuous schema for Hermes Agent options flow."""
    return vol.Schema(
        {
            vol.Optional(
                CONF_CHAT_MODEL,
                default=entry_options.get(CONF_CHAT_MODEL, DEFAULT_CHAT_MODEL),
            ): SelectSelector(
                SelectSelectorConfig(
                    options=model_options,
                    mode=SelectSelectorMode.DROPDOWN,
                    custom_value=True,
                )
            ),
            vol.Optional(
                CONF_LLM_HASS_API,
                default=entry_options.get(CONF_LLM_HASS_API, "none"),
            ): SelectSelector(
                SelectSelectorConfig(
                    options=hass_apis,
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_PROMPT,
                default=entry_options.get(CONF_PROMPT, DEFAULT_PROMPT),
            ): TemplateSelector(),
            vol.Optional(
                CONF_TEMPERATURE,
                default=entry_options.get(CONF_TEMPERATURE, DEFAULT_TEMPERATURE),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=0.0,
                    max=2.0,
                    step=0.05,
                    mode=NumberSelectorMode.SLIDER,
                )
            ),
            vol.Optional(
                CONF_TOP_P,
                default=entry_options.get(CONF_TOP_P, DEFAULT_TOP_P),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=0.0,
                    max=1.0,
                    step=0.05,
                    mode=NumberSelectorMode.SLIDER,
                )
            ),
            vol.Optional(
                CONF_MAX_TOKENS,
                default=entry_options.get(CONF_MAX_TOKENS, DEFAULT_MAX_TOKENS),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=64,
                    max=32768,
                    step=64,
                    mode=NumberSelectorMode.BOX,
                )
            ),
            vol.Optional(
                CONF_AI_TASK_MODEL,
                default=entry_options.get(CONF_AI_TASK_MODEL, DEFAULT_AI_TASK_MODEL),
            ): SelectSelector(
                SelectSelectorConfig(
                    options=model_options,
                    mode=SelectSelectorMode.DROPDOWN,
                    custom_value=True,
                )
            ),
            vol.Optional(
                CONF_AI_TASK_PROMPT,
                default=entry_options.get(CONF_AI_TASK_PROMPT, DEFAULT_AI_TASK_PROMPT),
            ): TemplateSelector(),
            vol.Optional(
                CONF_AI_TASK_TEMPERATURE,
                default=entry_options.get(
                    CONF_AI_TASK_TEMPERATURE, DEFAULT_AI_TASK_TEMPERATURE
                ),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=0.0,
                    max=2.0,
                    step=0.05,
                    mode=NumberSelectorMode.SLIDER,
                )
            ),
            vol.Optional(
                CONF_AI_TASK_MAX_TOKENS,
                default=entry_options.get(
                    CONF_AI_TASK_MAX_TOKENS, DEFAULT_AI_TASK_MAX_TOKENS
                ),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=64,
                    max=32768,
                    step=64,
                    mode=NumberSelectorMode.BOX,
                )
            ),
            vol.Optional(
                CONF_SCAN_INTERVAL,
                default=entry_options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=15,
                    max=3600,
                    step=5,
                    mode=NumberSelectorMode.BOX,
                    unit_of_measurement="s",
                )
            ),
            vol.Optional(
                CONF_DUAL_AI_ENABLED,
                default=entry_options.get(
                    CONF_DUAL_AI_ENABLED, DEFAULT_DUAL_AI_ENABLED
                ),
            ): BooleanSelector(),
            vol.Optional(
                CONF_SYS1_API_URL,
                default=entry_options.get(CONF_SYS1_API_URL, DEFAULT_SYS1_API_URL),
            ): TextSelector(),
            vol.Optional(
                CONF_SYS1_API_KEY,
                default=entry_options.get(CONF_SYS1_API_KEY, DEFAULT_SYS1_API_KEY),
            ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
            vol.Optional(
                CONF_SYS1_MODEL,
                default=entry_options.get(CONF_SYS1_MODEL, DEFAULT_SYS1_MODEL),
            ): SelectSelector(
                SelectSelectorConfig(
                    options=[
                        SelectOptionDict(
                            value="auto/system1-router",
                            label="OmniRoute auto/system1-router",
                        ),
                        SelectOptionDict(
                            value="auto/smart",
                            label="OmniRoute auto/smart",
                        ),
                        *model_options,
                    ],
                    mode=SelectSelectorMode.DROPDOWN,
                    custom_value=True,
                )
            ),
            vol.Optional(
                CONF_SYS1_PROMPT,
                default=entry_options.get(CONF_SYS1_PROMPT, DEFAULT_SYS1_PROMPT),
            ): TemplateSelector(),
            vol.Optional(
                CONF_SYS1_TEMPERATURE,
                default=entry_options.get(
                    CONF_SYS1_TEMPERATURE, DEFAULT_SYS1_TEMPERATURE
                ),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=0.0,
                    max=1.0,
                    step=0.05,
                    mode=NumberSelectorMode.SLIDER,
                )
            ),
            vol.Optional(
                CONF_SYS1_MAX_TOKENS,
                default=entry_options.get(
                    CONF_SYS1_MAX_TOKENS, DEFAULT_SYS1_MAX_TOKENS
                ),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=16,
                    max=1024,
                    step=8,
                    mode=NumberSelectorMode.BOX,
                )
            ),
            vol.Optional(
                CONF_SYS1_TIMEOUT,
                default=entry_options.get(CONF_SYS1_TIMEOUT, DEFAULT_SYS1_TIMEOUT),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=2.0,
                    max=60.0,
                    step=1.0,
                    mode=NumberSelectorMode.BOX,
                    unit_of_measurement="s",
                )
            ),
            vol.Optional(
                CONF_DUAL_AI_EXPOSED_ONLY,
                default=entry_options.get(
                    CONF_DUAL_AI_EXPOSED_ONLY, DEFAULT_DUAL_AI_EXPOSED_ONLY
                ),
            ): BooleanSelector(),
            vol.Optional(
                CONF_DUAL_AI_GRANULARITY,
                default=entry_options.get(
                    CONF_DUAL_AI_GRANULARITY, DEFAULT_DUAL_AI_GRANULARITY
                ),
            ): SelectSelector(
                SelectSelectorConfig(
                    options=[
                        SelectOptionDict(
                            value="full",
                            label="Full (On / Off / Toggle)",
                        ),
                        SelectOptionDict(
                            value="compact",
                            label="Compact (On / Off)",
                        ),
                        SelectOptionDict(
                            value="state_aware",
                            label="Minimal (State-aware single action)",
                        ),
                    ],
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_DUAL_AI_MAX_CHOICES,
                default=entry_options.get(
                    CONF_DUAL_AI_MAX_CHOICES, DEFAULT_DUAL_AI_MAX_CHOICES
                ),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=10,
                    max=255,
                    step=1,
                    mode=NumberSelectorMode.BOX,
                )
            ),
            vol.Optional(
                CONF_DUAL_AI_FAST_CONFIRM,
                default=entry_options.get(
                    CONF_DUAL_AI_FAST_CONFIRM, DEFAULT_DUAL_AI_FAST_CONFIRM
                ),
            ): BooleanSelector(),
            vol.Optional(
                CONF_ENABLE_FLEET_EVENT_BRIDGE,
                default=entry_options.get(
                    CONF_ENABLE_FLEET_EVENT_BRIDGE, DEFAULT_ENABLE_FLEET_EVENT_BRIDGE
                ),
            ): BooleanSelector(),
            vol.Optional(
                CONF_FLEET_EVENT_BRIDGE_DOMAINS,
                default=entry_options.get(
                    CONF_FLEET_EVENT_BRIDGE_DOMAINS, DEFAULT_FLEET_EVENT_BRIDGE_DOMAINS
                ),
            ): TextSelector(),
            vol.Optional(
                CONF_PLUGIN_API_URL,
                default=entry_options.get(CONF_PLUGIN_API_URL, DEFAULT_PLUGIN_API_URL),
            ): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
        }
    )


class HermesAgentOptionsFlowHandler(BaseOptionsFlow):
    """Handle Hermes Agent options."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize options flow."""
        self._config_entry_fallback = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        config_entry = (
            getattr(self, "_config_entry_fallback", None) or self.config_entry
        )
        entry_data = config_entry.data
        entry_options = dict(config_entry.options)

        # Fetch models from coordinator or direct client
        models = [DEFAULT_CHAT_MODEL]
        try:
            entry_store = self.hass.data.get(DOMAIN, {}).get(config_entry.entry_id, {})
            coordinator = entry_store.get("coordinator")
            if coordinator and coordinator.models:
                models = coordinator.models
            else:
                session = aiohttp_client.async_get_clientsession(self.hass)
                client = HermesAgentClient(
                    session=session,
                    api_url=entry_data[CONF_API_URL],
                    api_key=entry_data.get(CONF_API_KEY),
                )
                fetched = await client.async_get_models()
                if fetched:
                    models = fetched
        except Exception as err:
            LOGGER.debug("Could not fetch models for options flow: %s", err)

        model_options = [SelectOptionDict(value=m, label=m) for m in models]

        # Home Assistant LLM APIs
        hass_apis: list[SelectOptionDict] = [
            SelectOptionDict(
                value="none",
                label="No Control (Conversation Only)",
            )
        ]
        try:
            available_apis = llm.async_get_apis(self.hass)
            for api in available_apis:
                hass_apis.append(SelectOptionDict(value=api.id, label=api.name))
        except Exception as err:
            LOGGER.debug("Could not load HA LLM APIs: %s", err)

        schema = build_options_schema(entry_options, model_options, hass_apis)
        return self.async_show_form(step_id="init", data_schema=schema)
