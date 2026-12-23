"""Async client for the Hermes Agent API."""

from __future__ import annotations

import aiohttp
from homeassistant.exceptions import HomeAssistantError


class HermesAgentError(HomeAssistantError):
    """Base exception for Hermes Agent."""


class CannotConnect(HermesAgentError):
    """Error to indicate we cannot connect to Hermes Agent."""


class InvalidAuth(HermesAgentError):
    """Error to indicate invalid authentication token."""


class ModelNotFoundError(HermesAgentError):
    """Error to indicate requested model is not found."""


from .client_part1 import _HermesAgentClientPart1Mixin  # noqa: E402
from .client_part2 import _HermesAgentClientPart2Mixin  # noqa: E402
from .client_part3 import _HermesAgentClientPart3Mixin  # noqa: E402


class HermesAgentClient(
    _HermesAgentClientPart1Mixin,
    _HermesAgentClientPart2Mixin,
    _HermesAgentClientPart3Mixin,
):
    """Client for interacting with Hermes Agent Gateway and API."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        api_url: str,
        api_key: str | None = None,
        timeout: float = 300.0,
    ) -> None:
        """Initialize the Hermes Agent client."""
        self._session = session
        self._api_key = api_key
        self._timeout = timeout

        clean_url = api_url.rstrip("/")
        if clean_url.endswith("/v1"):
            self._v1_url = clean_url
            self._root_url = clean_url[:-3]
        else:
            self._v1_url = f"{clean_url}/v1"
            self._root_url = clean_url
