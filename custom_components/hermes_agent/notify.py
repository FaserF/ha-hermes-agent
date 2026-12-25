"""Notify platform and unified AegisBot delegation for Hermes Agent."""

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


def _build_smart_notify_payload(
    *,
    message: str,
    title: str | None = None,
    thread_id: str | int | None = None,
    chat_id: str | int | None = None,
    enrich: bool = True,
    inline_keyboard: list[Any] | str | None = None,
    disable_notification: bool = False,
    data: dict[str, Any] | None = None,
    topic: str | None = None,
    tag: str | None = None,
    replace_tag: bool | str = True,
    triage_tier: str | None = None,
    expandable_details: str | None = None,
    copy_buttons: list[dict[str, str]] | None = None,
    checklist: list[dict[str, Any]] | None = None,
    feedback: bool | None = None,
    effect: str | None = None,
    parse_mode: str | None = DEFAULT_PARSE_MODE,
) -> dict[str, Any]:
    """Normalize notification parameters into an ``aegisbot.smart_notify`` payload."""
    extra = dict(data) if data else {}
    eff_tier = str(
        triage_tier
        or extra.get("triage_tier")
        or extra.get("priority")
        or DEFAULT_TRIAGE_TIER
    )
    eff_topic = topic or extra.get("topic")
    eff_tag = tag or extra.get("tag")
    eff_category = extra.get("category")
    if not eff_category:
        if eff_tag:
            eff_category = str(eff_tag).strip().lower().replace("-", "_")[:48]
        elif eff_topic:
            eff_category = str(eff_topic).strip().lower()[:48]
    eff_effect = effect or extra.get("effect")
    eff_expandable = (
        expandable_details
        if expandable_details is not None
        else extra.get("expandable_details")
    )
    eff_copy_buttons = (
        copy_buttons if copy_buttons is not None else extra.get("copy_buttons")
    )
    eff_checklist = checklist if checklist is not None else extra.get("checklist")
    eff_feedback = feedback if feedback is not None else extra.get("feedback")
    if eff_feedback is None and eff_tier == "normal":
        eff_feedback = True

    payload: dict[str, Any] = {
        "message": message,
        "triage_tier": eff_tier,
        "enrich": bool(enrich),
        "disable_notification": bool(disable_notification),
        "parse_mode": str(parse_mode or extra.get("parse_mode") or DEFAULT_PARSE_MODE),
    }
    if title:
        payload["title"] = title
    if eff_topic:
        payload["topic"] = str(eff_topic)
    if eff_category:
        payload["category"] = str(eff_category)
    if eff_tag:
        payload["tag"] = str(eff_tag)
        payload["replace_tag"] = eff_tag if replace_tag is True else str(replace_tag)
    if thread_id is not None and str(thread_id).strip():
        raw_tid = str(thread_id).strip()
        payload["thread_id"] = (
            int(raw_tid) if raw_tid.lstrip("-").isdigit() else raw_tid
        )
    if chat_id is not None and str(chat_id).strip():
        raw_cid = str(chat_id).strip()
        payload["chat_id"] = int(raw_cid) if raw_cid.lstrip("-").isdigit() else raw_cid
    if eff_effect:
        payload["effect"] = str(eff_effect)
    if "milestone" in extra:
        payload["milestone"] = bool(extra["milestone"])
    if eff_expandable is not None:
        payload["expandable_details"] = str(eff_expandable)
    if eff_copy_buttons is not None:
        payload["copy_buttons"] = eff_copy_buttons
    if eff_checklist is not None:
        payload["checklist"] = eff_checklist
    if eff_feedback is not None:
        payload["feedback"] = bool(eff_feedback)
    if inline_keyboard is not None:
        payload["inline_keyboard"] = inline_keyboard
    for opt_key in (
        "clickAction",
        "url",
        "color",
        "image",
        "timeout",
        "sticky",
        "progress",
        "progress_max",
        "vibrationPattern",
        "alert_once",
        "notification_icon",
        "pixel_actions",
    ):
        if opt_key in extra and extra[opt_key] is not None:
            payload[opt_key] = extra[opt_key]
    return payload


async def async_delegate_notification(
    hass: HomeAssistant | None,
    client: HermesAgentClient,
    *,
    message: str,
    title: str | None = None,
    thread_id: str | None = None,
    chat_id: str | None = None,
    enrich: bool = True,
    inline_keyboard: list[Any] | str | None = None,
    disable_notification: bool = False,
    data: dict[str, Any] | None = None,
    topic: str | None = None,
    tag: str | None = None,
    replace_tag: bool = True,
    triage_tier: str | None = None,
    expandable_details: str | None = None,
    copy_buttons: list[dict[str, str]] | None = None,
    checklist: list[dict[str, Any]] | None = None,
    feedback: bool | None = None,
    effect: str | None = None,
    parse_mode: str | None = DEFAULT_PARSE_MODE,
) -> dict[str, Any]:
    """Delegate outbound notifications to ``aegisbot.smart_notify`` when available.

    Falls back to the Hermes gateway ``/api/ha/notify`` endpoint only if AegisBot's
    ``smart_notify`` service is not registered on this Home Assistant instance.
    """
    services = getattr(hass, "services", None)
    has_service = getattr(services, "has_service", None)
    if (
        hass is not None
        and callable(has_service)
        and has_service("aegisbot", "smart_notify") is True
    ):
        smart_payload = _build_smart_notify_payload(
            message=message,
            title=title,
            thread_id=thread_id,
            chat_id=chat_id,
            enrich=enrich,
            inline_keyboard=inline_keyboard,
            disable_notification=disable_notification,
            data=data,
            topic=topic,
            tag=tag,
            replace_tag=replace_tag,
            triage_tier=triage_tier,
            expandable_details=expandable_details,
            copy_buttons=copy_buttons,
            checklist=checklist,
            feedback=feedback,
            effect=effect,
            parse_mode=parse_mode,
        )
        res = await hass.services.async_call(
            "aegisbot",
            "smart_notify",
            smart_payload,
            blocking=True,
            return_response=True,
        )
        if isinstance(res, dict):
            return {"delegated_to": "aegisbot.smart_notify", **res}
        return {"ok": True, "delegated_to": "aegisbot.smart_notify"}

    _LOGGER.debug(
        "aegisbot.smart_notify service unavailable; falling back to gateway /api/ha/notify"
    )
    eff_tier = triage_tier or (data or {}).get("triage_tier") or DEFAULT_TRIAGE_TIER
    eff_feedback = feedback
    if eff_feedback is None and eff_tier == "normal":
        eff_feedback = True
    return await client.async_send_notification(
        message=message,
        title=title,
        thread_id=str(thread_id) if thread_id else None,
        chat_id=str(chat_id) if chat_id else None,
        enrich=bool(enrich),
        inline_keyboard=inline_keyboard,
        disable_notification=bool(disable_notification),
        data=data or None,
        topic=str(topic) if topic else None,
        tag=str(tag) if tag else None,
        replace_tag=bool(replace_tag),
        triage_tier=str(eff_tier),
        expandable_details=(
            str(expandable_details) if expandable_details is not None else None
        ),
        copy_buttons=copy_buttons,
        checklist=checklist,
        feedback=bool(eff_feedback) if eff_feedback is not None else None,
        effect=str(effect) if effect else None,
        parse_mode=str(parse_mode) if parse_mode else None,
    )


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
    """Hermes Agent Notify Entity delegating to AegisBot smart_notify."""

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
        """Send Bot API 9.x notification via AegisBot smart_notify (or gateway fallback)."""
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
        effect = data.get("effect") or kwargs.get("effect")
        parse_mode = data.get(
            "parse_mode", kwargs.get("parse_mode", DEFAULT_PARSE_MODE)
        )

        try:
            await async_delegate_notification(
                getattr(self, "hass", None),
                self._client,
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
                expandable_details=(
                    str(expandable_details) if expandable_details is not None else None
                ),
                copy_buttons=copy_buttons,
                checklist=checklist,
                feedback=bool(feedback) if feedback is not None else None,
                effect=str(effect) if effect else None,
                parse_mode=str(parse_mode) if parse_mode else None,
            )
        except Exception as err:
            _LOGGER.error("Failed to send notification via Hermes Agent: %s", err)
            raise
