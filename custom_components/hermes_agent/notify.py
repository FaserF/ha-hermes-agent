"""Notify platform for Hermes Agent integration."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.notify import (
    NotifyEntity,
    NotifyEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .client import HermesAgentClient
from .const import (
    DATA_CLIENT,
    DATA_COORDINATOR,
    DEFAULT_PARSE_MODE,
    DEFAULT_TRIAGE_TIER,
    DOMAIN,
)
from .coordinator import HermesAgentDataUpdateCoordinator
from .helpers import get_device_info

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Hermes Agent notify entity from a config entry."""
    entry_data = hass.data[DOMAIN][entry.entry_id]
    coordinator: HermesAgentDataUpdateCoordinator = entry_data[DATA_COORDINATOR]
    client: HermesAgentClient = entry_data[DATA_CLIENT]

    async_add_entities([HermesAgentNotifyEntity(coordinator, client, entry)])


class HermesAgentNotifyEntity(
    CoordinatorEntity[HermesAgentDataUpdateCoordinator], NotifyEntity
):
    """Hermes Agent Notify Entity with Bot API 9.x attribute support."""

    _attr_has_entity_name = True
    _attr_translation_key = "hermes_agent"
    _attr_name = "Hermes Agent"
    _attr_supported_features = NotifyEntityFeature.TITLE

    def __init__(
        self,
        coordinator: HermesAgentDataUpdateCoordinator,
        client: HermesAgentClient,
        entry: ConfigEntry,
    ) -> None:
        """Initialize notify entity."""
        super().__init__(coordinator)
        self._client = client
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_notify"
        self._attr_device_info = get_device_info(entry)

    async def async_send_message(
        self,
        message: str,
        title: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Send Bot API 9.x notification via Hermes Agent to Telegram."""
        data = dict(kwargs.get("data") or {})
        thread_id = data.get("thread_id") or kwargs.get("target")
        chat_id = data.get("chat_id")
        enrich = data.get("enrich", True)
        inline_keyboard = data.get("inline_keyboard")
        disable_notification = data.get("disable_notification", False)
        topic = data.get("topic") or kwargs.get("topic")
        tag = data.get("tag") or kwargs.get("tag")
        replace_tag = bool(data.get("replace_tag", kwargs.get("replace_tag", True)))
        triage_tier = (
            data.get("triage_tier")
            or data.get("priority")
            or kwargs.get("triage_tier")
            or DEFAULT_TRIAGE_TIER
        )
        expandable_details = data.get("expandable_details") or kwargs.get(
            "expandable_details"
        )
        copy_buttons = data.get("copy_buttons") or kwargs.get("copy_buttons")
        checklist = data.get("checklist") or kwargs.get("checklist")
        feedback = data.get("feedback", kwargs.get("feedback"))
        if feedback is None and triage_tier == "normal":
            feedback = True
        effect = data.get("effect") or kwargs.get("effect")
        parse_mode = data.get(
            "parse_mode", kwargs.get("parse_mode", DEFAULT_PARSE_MODE)
        )

        try:
            await self._client.async_send_notification(
                message=message,
                title=title,
                thread_id=str(thread_id) if thread_id else None,
                chat_id=str(chat_id) if chat_id else None,
                enrich=bool(enrich),
                inline_keyboard=inline_keyboard,
                disable_notification=bool(disable_notification),
                data=data,
                topic=str(topic) if topic else None,
                tag=str(tag) if tag else None,
                replace_tag=replace_tag,
                triage_tier=str(triage_tier),
                expandable_details=str(expandable_details)
                if expandable_details is not None
                else None,
                copy_buttons=copy_buttons,
                checklist=checklist,
                feedback=bool(feedback) if feedback is not None else None,
                effect=str(effect) if effect else None,
                parse_mode=str(parse_mode) if parse_mode else None,
            )
        except Exception as err:
            _LOGGER.error("Failed to send notification via Hermes Agent: %s", err)
            raise
