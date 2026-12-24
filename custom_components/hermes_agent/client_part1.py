# mypy: ignore-errors
"""Extracted methods (part 1) for HermesAgentClient."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

from .client import CannotConnect, HermesAgentError, InvalidAuth
from .const import LOGGER


class _HermesAgentClientPart1Mixin:
    """Mixin part 1 for HermesAgentClient."""

    async def async_get_run(self, run_id: str) -> dict[str, Any]:
        """Get status and output of a durable agent run."""
        url = f"{self._v1_url}/runs/{run_id}"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.get(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status != 200:
                        text = await resp.text()
                        raise HermesAgentError(
                            f"HTTP {resp.status} fetching run {run_id}: {text}"
                        )
                    return await resp.json()
        except TimeoutError as err:
            raise CannotConnect(f"Timeout getting run {run_id}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(f"ClientError getting run {run_id}: {err}") from err

    async def async_stop_run(self, run_id: str) -> dict[str, Any]:
        """Stop/cancel an in-progress agent run."""
        url = f"{self._v1_url}/runs/{run_id}/stop"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.post(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status != 200:
                        text = await resp.text()
                        raise HermesAgentError(
                            f"HTTP {resp.status} stopping run {run_id}: {text}"
                        )
                    return await resp.json()
        except TimeoutError as err:
            raise CannotConnect(f"Timeout stopping run {run_id}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(f"ClientError stopping run {run_id}: {err}") from err

    async def async_steer_run(self, run_id: str, message: str) -> dict[str, Any]:
        """Inject guidance or instruction into an active run."""
        url = f"{self._v1_url}/runs/{run_id}/steer"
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
                            f"HTTP {resp.status} steering run {run_id}: {text}"
                        )
                    return await resp.json()
        except TimeoutError as err:
            raise CannotConnect(f"Timeout steering run {run_id}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(f"ClientError steering run {run_id}: {err}") from err

    async def async_approve_run(
        self, run_id: str, action: str = "approve", response: str | None = None
    ) -> dict[str, Any]:
        """Approve or reject a pending run tool execution."""
        url = f"{self._v1_url}/runs/{run_id}/approval"
        headers = self._get_headers()
        payload: dict[str, Any] = {"action": action}
        if response:
            payload["response"] = response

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
                            f"HTTP {resp.status} approving run {run_id}: {text}"
                        )
                    return await resp.json()
        except TimeoutError as err:
            raise CannotConnect(f"Timeout resolving approval for {run_id}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(f"ClientError resolving approval: {err}") from err

    async def async_fork_session(self, session_id: str) -> dict[str, Any]:
        """Fork an existing conversation session into a branch."""
        url = f"{self._root_url}/api/sessions/{session_id}/fork"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.post(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status not in (200, 201):
                        text = await resp.text()
                        raise HermesAgentError(
                            f"HTTP {resp.status} forking session {session_id}: {text}"
                        )
                    return await resp.json()
        except TimeoutError as err:
            raise CannotConnect(f"Timeout forking session {session_id}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(
                f"ClientError forking session {session_id}: {err}"
            ) from err

    async def async_delete_session(self, session_id: str) -> dict[str, Any]:
        """Delete an old session from Hermes Agent."""
        url = f"{self._root_url}/api/sessions/{session_id}"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.delete(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status not in (200, 204):
                        text = await resp.text()
                        raise HermesAgentError(
                            f"HTTP {resp.status} deleting session {session_id}: {text}"
                        )
                    return {"deleted": True, "session_id": session_id}
        except TimeoutError as err:
            raise CannotConnect(f"Timeout deleting session {session_id}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(
                f"ClientError deleting session {session_id}: {err}"
            ) from err

    async def async_get_session_messages(self, session_id: str) -> list[dict[str, Any]]:
        """Fetch transcript messages for a session."""
        url = f"{self._root_url}/api/sessions/{session_id}/messages"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.get(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status != 200:
                        return []
                    data = await resp.json()
                    return data.get("messages", []) if isinstance(data, dict) else []
        except Exception as err:
            LOGGER.debug("Could not fetch messages for session %s: %s", session_id, err)
            return []

    async def async_get_capabilities(self) -> dict[str, Any]:
        """Fetch Hermes Agent capabilities manifest."""
        url = f"{self._v1_url}/capabilities"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.get(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status != 200:
                        return {}
                    return await resp.json()
        except Exception as err:
            LOGGER.debug("Could not fetch capabilities: %s", err)
            return {}

    async def async_get_model_options(self) -> dict[str, Any]:
        """Fetch Hermes Agent model providers and options."""
        url = f"{self._root_url}/api/model/options"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.get(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status != 200:
                        return {}
                    return await resp.json()
        except Exception as err:
            LOGGER.debug("Could not fetch model options: %s", err)
            return {}

    async def async_send_notification(
        self,
        message: str,
        title: str | None = None,
        thread_id: str | None = None,
        chat_id: str | None = None,
        enrich: bool = True,
        inline_keyboard: list[Any] | str | None = None,
        disable_notification: bool = False,
        data: dict[str, Any] | None = None,
        *,
        topic: str | None = None,
        tag: str | None = None,
        replace_tag: bool = True,
        triage_tier: str | None = None,
        expandable_details: str | None = None,
        copy_buttons: list[dict[str, str]] | None = None,
        checklist: list[dict[str, Any]] | None = None,
        feedback: bool | None = None,
        effect: str | None = None,
        parse_mode: str | None = "HTML",
    ) -> dict[str, Any]:
        """Send Bot API 9.x notification through Hermes Agent to Telegram."""
        url = f"{self._root_url}/api/ha/notify"
        headers = self._get_headers()
        merged_data: dict[str, Any] = dict(data) if data else {}

        eff_topic = topic if topic is not None else merged_data.get("topic")
        eff_tag = tag if tag is not None else merged_data.get("tag")
        eff_replace_tag = bool(
            merged_data.get("replace_tag", replace_tag)
            if replace_tag is True and "replace_tag" in merged_data
            else replace_tag
        )
        eff_tier = (
            triage_tier
            or merged_data.get("triage_tier")
            or merged_data.get("priority")
            or "normal"
        )
        eff_expandable = (
            expandable_details
            if expandable_details is not None
            else merged_data.get("expandable_details")
        )
        eff_copy_buttons = (
            copy_buttons
            if copy_buttons is not None
            else merged_data.get("copy_buttons")
        )
        eff_checklist = (
            checklist if checklist is not None else merged_data.get("checklist")
        )
        eff_feedback = (
            feedback if feedback is not None else merged_data.get("feedback")
        )
        if eff_feedback is None and eff_tier == "normal":
            eff_feedback = True
        eff_effect = effect if effect is not None else merged_data.get("effect")
        eff_parse_mode = (
            parse_mode
            if parse_mode is not None
            else merged_data.get("parse_mode", "HTML")
        )

        merged_data["triage_tier"] = str(eff_tier)
        if eff_topic:
            merged_data["topic"] = str(eff_topic)
        if eff_tag:
            merged_data["tag"] = str(eff_tag)
            merged_data["replace_tag"] = eff_replace_tag
        if eff_expandable:
            merged_data["expandable_details"] = str(eff_expandable)
        if eff_copy_buttons is not None:
            merged_data["copy_buttons"] = eff_copy_buttons
        if eff_checklist is not None:
            merged_data["checklist"] = eff_checklist
        if eff_feedback is not None:
            merged_data["feedback"] = bool(eff_feedback)
        if eff_effect:
            merged_data["effect"] = str(eff_effect)
        if eff_parse_mode:
            merged_data["parse_mode"] = str(eff_parse_mode)

        payload: dict[str, Any] = {
            "message": message,
            "title": title or "",
            "enrich": bool(enrich),
            "disable_notification": bool(disable_notification),
            "triage_tier": str(eff_tier),
            "data": merged_data,
        }
        if thread_id:
            payload["thread_id"] = str(thread_id)
        if chat_id:
            payload["chat_id"] = str(chat_id)
        if inline_keyboard is not None:
            payload["inline_keyboard"] = inline_keyboard
        if eff_topic:
            payload["topic"] = str(eff_topic)
        if eff_tag:
            payload["tag"] = str(eff_tag)
            payload["replace_tag"] = eff_replace_tag
        if eff_expandable:
            payload["expandable_details"] = str(eff_expandable)
        if eff_copy_buttons is not None:
            payload["copy_buttons"] = eff_copy_buttons
        if eff_checklist is not None:
            payload["checklist"] = eff_checklist
        if eff_feedback is not None:
            payload["feedback"] = bool(eff_feedback)
        if eff_effect:
            payload["effect"] = str(eff_effect)
        if eff_parse_mode:
            payload["parse_mode"] = str(eff_parse_mode)

        primary_error: Exception | None = None
        try:
            async with asyncio.timeout(12.0):
                async with self._session.post(
                    url, headers=headers, json=payload
                ) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid gateway API key (API_SERVER_KEY)")
                    if resp.status in (200, 201):
                        return await resp.json()
                    text = await resp.text()
                    primary_error = HermesAgentError(
                        f"HTTP {resp.status} sending notification: {text}"
                    )
                    if resp.status < 500:
                        raise primary_error
        except InvalidAuth:
            raise
        except (TimeoutError, aiohttp.ClientError, OSError, HermesAgentError) as err:
            primary_error = err
            LOGGER.warning("Primary /api/ha/notify failed (%s)", err)

        if primary_error is not None:
            raise primary_error
        raise CannotConnect("Failed to send notification via /api/ha/notify")

    async def async_create_job(
        self,
        name: str,
        schedule: str,
        prompt: str,
        *,
        enabled: bool = True,
        channel: str | None = None,
        model: str | None = None,
    ) -> dict[str, Any]:
        """Create a new scheduled Cron job in Hermes Agent."""
        url = f"{self._root_url}/api/jobs"
        payload: dict[str, Any] = {
            "name": name,
            "schedule": schedule,
            "prompt": prompt,
            "enabled": enabled,
        }
        if channel:
            payload["channel"] = channel
        if model:
            payload["model"] = model
        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.post(
                    url, headers=self._get_headers(), json=payload
                ) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status not in (200, 201):
                        text = await resp.text()
                        raise HermesAgentError(
                            f"HTTP {resp.status} creating job: {text}"
                        )
                    return await resp.json()
        except TimeoutError as err:
            raise CannotConnect("Timeout creating job") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(f"ClientError creating job: {err}") from err

    async def async_update_job(self, job_id: str, **fields: Any) -> dict[str, Any]:
        """Update an existing scheduled Cron job."""
        url = f"{self._root_url}/api/jobs/{job_id}"
        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.patch(
                    url, headers=self._get_headers(), json=fields
                ) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status not in (200, 204):
                        text = await resp.text()
                        raise HermesAgentError(
                            f"HTTP {resp.status} updating job {job_id}: {text}"
                        )
                    if resp.status == 204:
                        return {"ok": True, "job_id": job_id}
                    return await resp.json()
        except TimeoutError as err:
            raise CannotConnect(f"Timeout updating job {job_id}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(f"ClientError updating job {job_id}: {err}") from err

    async def async_delete_job(self, job_id: str) -> dict[str, Any]:
        """Delete a scheduled Cron job."""
        url = f"{self._root_url}/api/jobs/{job_id}"
        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.delete(
                    url, headers=self._get_headers()
                ) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid authentication token")
                    if resp.status not in (200, 204):
                        text = await resp.text()
                        raise HermesAgentError(
                            f"HTTP {resp.status} deleting job {job_id}: {text}"
                        )
                    return {"ok": True, "job_id": job_id}
        except TimeoutError as err:
            raise CannotConnect(f"Timeout deleting job {job_id}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(f"ClientError deleting job {job_id}: {err}") from err
