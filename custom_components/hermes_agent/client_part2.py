# mypy: ignore-errors
"""Extracted methods (part 2) for HermesAgentClient."""

from __future__ import annotations

import asyncio
import time
from typing import Any

import aiohttp

from .client import CannotConnect, HermesAgentError, InvalidAuth, ModelNotFoundError
from .const import DEFAULT_CHAT_MODEL, LOGGER
from .omniroute_spec_helpers import (
    DEFAULT_MAX_RETRIES_PER_MODEL,
    RETRY_STATUS_CODES,
    compute_backoff_seconds,
)


class _HermesAgentClientPart2Mixin:
    """Mixin part 2 for HermesAgentClient."""

    def _get_headers(self) -> dict[str, str]:
        """Build request headers."""
        headers = {
            "User-Agent": "HomeAssistant-HermesAgent",
            "Accept": "application/json",
        }
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    async def async_check_health(self) -> dict[str, Any]:
        """Check Hermes Agent health and connectivity."""
        url = f"{self._root_url}/health"
        headers = self._get_headers()
        start_time = time.monotonic()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.get(url, headers=headers) as resp:
                    latency = round((time.monotonic() - start_time) * 1000, 2)
                    if resp.status == 401:
                        raise InvalidAuth("Invalid gateway API key (API_SERVER_KEY)")
                    if resp.status != 200:
                        text = await resp.text()
                        raise CannotConnect(
                            f"HTTP {resp.status} checking health: {text}"
                        )

                    data = await resp.json()
                    return {
                        "reachable": True,
                        "status": data.get("status", "ok"),
                        "platform": data.get("platform", "hermes-agent"),
                        "version": data.get("version", "unknown"),
                        "latency_ms": latency,
                    }
        except TimeoutError as err:
            raise CannotConnect(f"Timeout connecting to Hermes Agent at {url}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(
                f"ClientError connecting to Hermes Agent at {url}: {err}"
            ) from err

    async def async_get_health_detailed(self) -> dict[str, Any]:
        """Fetch detailed health status including readiness and platforms."""
        url = f"{self._root_url}/health/detailed"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.get(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid gateway API key (API_SERVER_KEY)")
                    if resp.status != 200:
                        text = await resp.text()
                        raise CannotConnect(
                            f"HTTP {resp.status} fetching detailed health: {text}"
                        )
                    return await resp.json()
        except TimeoutError as err:
            raise CannotConnect(f"Timeout fetching detailed health from {url}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(
                f"ClientError fetching detailed health from {url}: {err}"
            ) from err

    async def async_get_models(self) -> list[str]:
        """Fetch available models from Hermes Agent."""
        url = f"{self._v1_url}/models"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.get(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status != 200:
                        text = await resp.text()
                        raise CannotConnect(
                            f"HTTP {resp.status} while fetching models: {text}"
                        )

                    data = await resp.json()
                    models = [
                        m["id"]
                        for m in data.get("data", [])
                        if isinstance(m, dict) and "id" in m
                    ]
                    if not models:
                        models = [DEFAULT_CHAT_MODEL]
                    return models
        except TimeoutError as err:
            raise CannotConnect(f"Timeout connecting to Hermes Agent at {url}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(
                f"ClientError fetching models from {url}: {err}"
            ) from err

    async def async_chat_completion(
        self,
        messages: list[dict[str, Any]],
        model: str = DEFAULT_CHAT_MODEL,
        temperature: float = 0.7,
        top_p: float = 1.0,
        max_tokens: int = 2048,
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str | dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute chat completion through Hermes Agent."""
        url = f"{self._v1_url}/chat/completions"
        headers = self._get_headers()

        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": max_tokens,
            "stream": False,
        }
        if tools:
            payload["tools"] = tools
        if tool_choice:
            payload["tool_choice"] = tool_choice

        for attempt in range(DEFAULT_MAX_RETRIES_PER_MODEL + 1):
            try:
                async with asyncio.timeout(self._timeout):
                    async with self._session.post(
                        url, headers=headers, json=payload
                    ) as resp:
                        if resp.status == 401:
                            raise InvalidAuth(
                                "Invalid authentication token for chat completion"
                            )
                        if resp.status == 404:
                            raise ModelNotFoundError(
                                f"Model '{model}' not found in Hermes Agent"
                            )
                        if (
                            resp.status in RETRY_STATUS_CODES
                            and attempt < DEFAULT_MAX_RETRIES_PER_MODEL
                        ):
                            resp_headers = getattr(resp, "headers", None)
                            retry_after = (
                                resp_headers.get("Retry-After")
                                if resp_headers is not None
                                and hasattr(resp_headers, "get")
                                else None
                            )
                            delay = compute_backoff_seconds(
                                attempt, retry_after_header=retry_after
                            )
                            LOGGER.debug(
                                "Retrying Hermes chat completion after HTTP %s in %.2fs",
                                resp.status,
                                delay,
                            )
                            await asyncio.sleep(delay)
                            continue
                        if resp.status != 200:
                            err_text = await resp.text()
                            raise HermesAgentError(
                                f"HTTP {resp.status} in chat completion: {err_text}"
                            )
                        return await resp.json()
            except TimeoutError as err:
                if attempt < DEFAULT_MAX_RETRIES_PER_MODEL:
                    await asyncio.sleep(compute_backoff_seconds(attempt))
                    continue
                raise CannotConnect(
                    f"Timeout waiting for Hermes Agent completion at {url}"
                ) from err
            except aiohttp.ClientError as err:
                if attempt < DEFAULT_MAX_RETRIES_PER_MODEL:
                    await asyncio.sleep(compute_backoff_seconds(attempt))
                    continue
                raise CannotConnect(
                    f"ClientError during chat completion at {url}: {err}"
                ) from err
        raise HermesAgentError("Exhausted retries in chat completion")

    async def async_get_sessions(self) -> list[dict[str, Any]]:
        """Fetch list of conversation sessions from Hermes Agent."""
        url = f"{self._root_url}/api/sessions"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.get(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status != 200:
                        return []
                    data = await resp.json()
                    if isinstance(data, list):
                        return data
                    if isinstance(data, dict):
                        return (
                            data.get("data")
                            if "data" in data
                            else data.get("sessions", [])
                        )
                    return []
        except Exception as err:
            LOGGER.debug("Could not fetch sessions: %s", err)
            return []

    async def async_create_session(self, title: str | None = None) -> dict[str, Any]:
        """Create a new conversation session in Hermes Agent."""
        url = f"{self._root_url}/api/sessions"
        headers = self._get_headers()
        payload = {"title": title} if title else {}

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.post(
                    url, headers=headers, json=payload
                ) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status not in (200, 201):
                        text = await resp.text()
                        raise HermesAgentError(
                            f"HTTP {resp.status} creating session: {text}"
                        )
                    return await resp.json()
        except TimeoutError as err:
            raise CannotConnect(f"Timeout creating session at {url}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(
                f"ClientError creating session at {url}: {err}"
            ) from err

    async def async_send_session_chat(
        self, session_id: str, message: str
    ) -> dict[str, Any]:
        """Send message into a specific session."""
        url = f"{self._root_url}/api/sessions/{session_id}/chat"
        headers = self._get_headers()
        payload = {"message": message}

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.post(
                    url, headers=headers, json=payload
                ) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status != 200:
                        text = await resp.text()
                        raise HermesAgentError(
                            f"HTTP {resp.status} sending session chat: {text}"
                        )
                    return await resp.json()
        except TimeoutError as err:
            raise CannotConnect(f"Timeout chatting with session {session_id}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(
                f"ClientError chatting with session {session_id}: {err}"
            ) from err

    async def async_get_jobs(self) -> list[dict[str, Any]]:
        """Fetch list of scheduled background jobs."""
        url = f"{self._root_url}/api/jobs"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.get(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status != 200:
                        return []
                    data = await resp.json()
                    if isinstance(data, list):
                        return data
                    if isinstance(data, dict):
                        return (
                            data.get("data") if "data" in data else data.get("jobs", [])
                        )
                    return []
        except Exception as err:
            LOGGER.debug("Could not fetch jobs: %s", err)
            return []

    async def async_pause_job(self, job_id: str) -> dict[str, Any]:
        """Pause or unpause a scheduled job."""
        url = f"{self._root_url}/api/jobs/{job_id}/pause"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.post(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status != 200:
                        text = await resp.text()
                        raise HermesAgentError(
                            f"HTTP {resp.status} pausing job {job_id}: {text}"
                        )
                    return await resp.json()
        except TimeoutError as err:
            raise CannotConnect(f"Timeout pausing job {job_id}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(f"ClientError pausing job {job_id}: {err}") from err

    async def async_get_skills(self) -> list[dict[str, Any]]:
        """Fetch active agent skills."""
        url = f"{self._v1_url}/skills"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.get(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status != 200:
                        return []
                    data = await resp.json()
                    return data.get("data", []) if isinstance(data, dict) else []
        except Exception as err:
            LOGGER.debug("Could not fetch skills: %s", err)
            return []

    async def async_get_toolsets(self) -> list[dict[str, Any]]:
        """Fetch active agent toolsets."""
        url = f"{self._v1_url}/toolsets"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.get(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status != 200:
                        return []
                    data = await resp.json()
                    return data.get("data", []) if isinstance(data, dict) else []
        except Exception as err:
            LOGGER.debug("Could not fetch toolsets: %s", err)
            return []

    async def async_resume_job(self, job_id: str) -> dict[str, Any]:
        """Resume a paused scheduled job."""
        url = f"{self._root_url}/api/jobs/{job_id}/resume"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.post(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status != 200:
                        text = await resp.text()
                        raise HermesAgentError(
                            f"HTTP {resp.status} resuming job {job_id}: {text}"
                        )
                    return await resp.json()
        except TimeoutError as err:
            raise CannotConnect(f"Timeout resuming job {job_id}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(f"ClientError resuming job {job_id}: {err}") from err

    async def async_run_job(self, job_id: str) -> dict[str, Any]:
        """Trigger an immediate run of a scheduled job."""
        url = f"{self._root_url}/api/jobs/{job_id}/run"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.post(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status != 200:
                        text = await resp.text()
                        raise HermesAgentError(
                            f"HTTP {resp.status} triggering job {job_id}: {text}"
                        )
                    return await resp.json()
        except TimeoutError as err:
            raise CannotConnect(f"Timeout triggering job {job_id}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(f"ClientError triggering job {job_id}: {err}") from err

    async def async_start_run(
        self,
        input_text: str,
        model: str | None = None,
        session_id: str | None = None,
        deliver: str | None = None,
        thread_id: str | None = None,
    ) -> dict[str, Any]:
        """Start a durable background agent run."""
        url = f"{self._v1_url}/runs"
        headers = self._get_headers()
        payload: dict[str, Any] = {"input": input_text}
        if model:
            payload["model"] = model
        if session_id:
            payload["session_id"] = session_id
        if deliver:
            payload["deliver"] = deliver
        if thread_id:
            payload["thread_id"] = str(thread_id)

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.post(
                    url, headers=headers, json=payload
                ) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status not in (200, 201, 202):
                        text = await resp.text()
                        raise HermesAgentError(
                            f"HTTP {resp.status} starting run: {text}"
                        )
                    return await resp.json()
        except TimeoutError as err:
            raise CannotConnect(f"Timeout starting run at {url}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(f"ClientError starting run at {url}: {err}") from err

    async def async_undo_autopilot_action(
        self, action_id: str | None = None
    ) -> dict[str, Any]:
        """Request undo of the last (or specified) autopilot action on the gateway."""
        url = f"{self._root_url}/api/autopilot/undo"
        headers = self._get_headers()
        payload = {"action_id": action_id} if action_id else {}

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.post(
                    url, headers=headers, json=payload
                ) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status not in (200, 201, 202):
                        text = await resp.text()
                        raise HermesAgentError(
                            f"HTTP {resp.status} undoing autopilot action: {text}"
                        )
                    return await resp.json()
        except TimeoutError as err:
            raise CannotConnect(f"Timeout undoing autopilot action at {url}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(
                f"ClientError undoing autopilot action at {url}: {err}"
            ) from err
