"""Config flow for Hermes Agent integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import aiohttp_client
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .client import CannotConnect, HermesAgentClient, InvalidAuth
from .config_flow_base import (
    BaseConfigFlow,
    build_password_selector,
    build_url_selector,
)
from .config_flow_options import HermesAgentOptionsFlowHandler
from .const import (
    CONF_API_KEY,
    CONF_API_URL,
    DEFAULT_API_URL,
    DEFAULT_NAME,
    DOMAIN,
    LOGGER,
)

__all__ = ["HermesAgentConfigFlow", "HermesAgentOptionsFlowHandler"]


class HermesAgentConfigFlow(BaseConfigFlow, domain=DOMAIN):
    """Handle a config flow for Hermes Agent."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            api_url = user_input[CONF_API_URL].rstrip("/")
            api_key = user_input.get(CONF_API_KEY)

            # Prevent duplicate instances with identical normalized API URL
            await self.async_set_unique_id(api_url.lower())
            self._abort_if_unique_id_configured()

            session = aiohttp_client.async_get_clientsession(self.hass)
            client = HermesAgentClient(
                session=session, api_url=api_url, api_key=api_key
            )

            try:
                health = await client.async_check_health()
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except Exception as err:
                LOGGER.exception(
                    "Unexpected exception connecting to Hermes Agent: %s", err
                )
                errors["base"] = "unknown"
            else:
                title = f"{DEFAULT_NAME} ({health.get('version', 'Gateway')})"
                return await self.async_finish_with_privacy(
                    title=title, data=user_input
                )

        data_schema = vol.Schema(
            {
                vol.Required(CONF_API_URL, default=DEFAULT_API_URL): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.URL)
                ),
                vol.Optional(CONF_API_KEY): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
            }
        )

        return self.async_show_start_screen(data_schema, errors=errors)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Handle reconfiguration of Hermes Agent endpoint."""
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            api_url = user_input[CONF_API_URL].rstrip("/")
            api_key = user_input.get(CONF_API_KEY)
            client = HermesAgentClient(
                session=aiohttp_client.async_get_clientsession(self.hass),
                api_url=api_url,
                api_key=api_key,
            )
            try:
                await client.async_check_health()
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            else:
                return await self.async_reconfigure_entry(
                    {CONF_API_URL: api_url, CONF_API_KEY: api_key}
                )
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_API_URL, default=entry.data.get(CONF_API_URL, DEFAULT_API_URL)
                ): build_url_selector(),
                vol.Optional(
                    CONF_API_KEY, default=entry.data.get(CONF_API_KEY, "")
                ): build_password_selector(),
            }
        )
        return self.async_show_form(
            step_id="reconfigure", data_schema=schema, errors=errors
        )

    async def async_step_reauth(
        self, entry_data: dict[str, Any]
    ) -> config_entries.ConfigFlowResult:
        """Handle reauthentication request."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Confirm updated API key for Hermes Agent."""
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            api_key = user_input.get(CONF_API_KEY)
            client = HermesAgentClient(
                session=aiohttp_client.async_get_clientsession(self.hass),
                api_url=entry.data[CONF_API_URL],
                api_key=api_key,
            )
            try:
                await client.async_check_health()
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            else:
                return await self.async_reauth_entry({CONF_API_KEY: api_key})
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {vol.Required(CONF_API_KEY): build_password_selector()}
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Create the options flow."""
        return HermesAgentOptionsFlowHandler(config_entry)
