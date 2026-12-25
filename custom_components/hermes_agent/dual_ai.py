"""System 1 fast pre-router and satellite context enrichment for Hermes Agent."""

from __future__ import annotations

import asyncio
import datetime
import json
import re
from typing import Any

import aiohttp
from homeassistant.components import conversation
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    area_registry as ar,
)
from homeassistant.helpers import (
    device_registry as dr,
)
from homeassistant.helpers import (
    entity_registry as er,
)
from homeassistant.helpers import (
    service as service_helper,
)
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_DUAL_AI_EXPOSED_ONLY,
    CONF_DUAL_AI_FAST_CONFIRM,
    CONF_DUAL_AI_GRANULARITY,
    CONF_DUAL_AI_MAX_CHOICES,
    CONF_SYS1_API_KEY,
    CONF_SYS1_API_URL,
    CONF_SYS1_MAX_TOKENS,
    CONF_SYS1_MODEL,
    CONF_SYS1_PROMPT,
    CONF_SYS1_TEMPERATURE,
    CONF_SYS1_TIMEOUT,
    DEFAULT_DUAL_AI_EXPOSED_ONLY,
    DEFAULT_DUAL_AI_FAST_CONFIRM,
    DEFAULT_DUAL_AI_GRANULARITY,
    DEFAULT_DUAL_AI_MAX_CHOICES,
    DEFAULT_SYS1_API_URL,
    DEFAULT_SYS1_MAX_TOKENS,
    DEFAULT_SYS1_MODEL,
    DEFAULT_SYS1_PROMPT,
    DEFAULT_SYS1_TEMPERATURE,
    DEFAULT_SYS1_TIMEOUT,
    LOGGER,
)
from .omniroute_spec_helpers import (
    TTLLRUCache,
    strip_think_tags,
)

strip_thinking = strip_think_tags
_SYS1_TRIAGE_CACHE = TTLLRUCache(max_entries=128, default_ttl_seconds=60.0)

VALID_DOMAINS: frozenset[str] = frozenset(
    {
        "light",
        "switch",
        "climate",
        "fan",
        "cover",
        "media_player",
        "script",
        "scene",
        "weather",
    }
)

ACTION_SERVICE_MAP: dict[str, str] = {
    "TURN_ON": "turn_on",
    "TURN_OFF": "turn_off",
    "TOGGLE": "toggle",
    "OPEN": "open_cover",
    "CLOSE": "close_cover",
    "EXECUTE": "turn_on",
}

COLOR_TEMP_PRESETS_KELVIN: dict[str, int] = {
    "warm white": 2700,
    "soft white": 3000,
    "neutral white": 4000,
    "daylight": 4500,
    "cool white": 5500,
}

RGB_COLOR_PRESETS: dict[str, tuple[int, int, int]] = {
    "red": (255, 0, 0),
    "green": (0, 255, 0),
    "blue": (0, 0, 255),
    "yellow": (255, 255, 0),
    "orange": (255, 165, 0),
    "purple": (128, 0, 128),
    "pink": (255, 105, 180),
    "cyan": (0, 255, 255),
    "teal": (0, 128, 128),
    "magenta": (255, 0, 255),
    "white": (255, 255, 255),
}


def normalize_text(text: str) -> str:
    """Normalize curly quotes/apostrophes and whitespace."""
    return (
        text.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .strip()
    )


def resolve_context(hass: HomeAssistant, device_id: str | None) -> tuple[str, str]:
    """Resolve originating (room, device) names from device_id."""
    room = "Unknown Area"
    device = "Unknown Device"
    if not device_id:
        return room, device
    try:
        dev_reg = dr.async_get(hass)
        area_reg = ar.async_get(hass)
        dev_entry = dev_reg.async_get(device_id)
        if dev_entry is None:
            return room, device
        device = dev_entry.name_by_user or dev_entry.name or device
        if dev_entry.area_id:
            area_entry = area_reg.async_get_area(dev_entry.area_id)
            if area_entry and area_entry.name:
                room = area_entry.name
    except Exception as err:  # noqa: BLE001
        LOGGER.debug("Context resolution failed for device_id=%s: %s", device_id, err)
    return room, device


def _is_entity_exposed(hass: HomeAssistant, entity_id: str) -> bool:
    """Return True if entity is exposed to Home Assistant Assist."""
    try:
        from homeassistant.components.homeassistant.exposed_entities import (
            async_should_expose,
        )

        return bool(async_should_expose(hass, conversation.DOMAIN, entity_id))
    except Exception:  # noqa: BLE001
        return True


def extract_light_attributes(user_text: str) -> dict[str, Any]:
    """Extract brightness_pct, color_temp_kelvin, and rgb_color from user text."""
    lower = normalize_text(user_text).lower()
    attrs: dict[str, Any] = {}
    pct_match = re.search(r"\b(\d{1,3})\s*(?:%|percent\b|prozent\b)", lower)
    if pct_match:
        attrs["brightness_pct"] = max(0, min(100, int(pct_match.group(1))))
    for preset_name, kelvin in COLOR_TEMP_PRESETS_KELVIN.items():
        if preset_name in lower:
            attrs["color_temp_kelvin"] = kelvin
            break
    if "color_temp_kelvin" not in attrs:
        for color_name, rgb in RGB_COLOR_PRESETS.items():
            if re.search(rf"\b{re.escape(color_name)}\b", lower):
                attrs["rgb_color"] = list(rgb)
                break
    return attrs


async def _build_choices(
    hass: HomeAssistant,
    user_text: str,
    room_context: str,
    exposed_only: bool,
    granularity: str,
    max_choices: int,
) -> tuple[list[str], dict[str, dict[str, Any]]]:
    """Build prioritized action choices and metadata map capped at max_choices."""
    query_words = {
        w
        for w in re.findall(r"[a-z0-9]+", normalize_text(user_text).lower())
        if len(w) >= 2
    }
    ent_reg = er.async_get(hass)
    area_reg = ar.async_get(hass)
    dev_reg = dr.async_get(hass)

    script_descriptions: dict[str, Any] = {}
    try:
        all_descs = await service_helper.async_get_all_descriptions(hass)
        script_descriptions = all_descs.get("script", {}) or {}
    except Exception as err:  # noqa: BLE001
        LOGGER.debug("Could not fetch script descriptions: %s", err)

    candidates: list[tuple[int, str, dict[str, Any]]] = []
    for state in hass.states.async_all():
        entity_id = state.entity_id
        domain = entity_id.split(".", 1)[0]
        if domain not in VALID_DOMAINS or state.state in ("unavailable", "unknown"):
            continue
        is_exposed = _is_entity_exposed(hass, entity_id)
        if exposed_only and not is_exposed:
            continue

        friendly = normalize_text(state.attributes.get("friendly_name") or entity_id)
        area_name = ""
        try:
            ent_entry = ent_reg.async_get(entity_id)
            area_id = ent_entry.area_id if ent_entry else None
            if not area_id and ent_entry and ent_entry.device_id:
                dev_entry = dev_reg.async_get(ent_entry.device_id)
                area_id = dev_entry.area_id if dev_entry else None
            if area_id:
                area_obj = area_reg.async_get_area(area_id)
                if area_obj and area_obj.name:
                    area_name = area_obj.name
        except Exception as err:  # noqa: BLE001
            LOGGER.debug("Area lookup failed for %s: %s", entity_id, err)

        label_suffix = f" ({friendly} - {area_name})" if area_name else f" ({friendly})"
        score = 100 if is_exposed else 0
        searchable = f"{entity_id} {friendly} {area_name}".lower()
        for w in query_words:
            if w in searchable:
                score += 30
        if area_name and room_context.lower() == area_name.lower():
            score += 20

        actions: list[tuple[str, str, dict[str, Any]]] = []
        if domain == "weather":
            actions.append(("GET_WEATHER", "get_forecasts", {}))
        elif domain in ("script", "scene"):
            svc_name = entity_id.split(".", 1)[1]
            fields = (
                ((script_descriptions.get(svc_name) or {}).get("fields") or {})
                if domain == "script"
                else {}
            )
            if fields:
                template_obj = dict.fromkeys(fields, "")
                actions.append(
                    (
                        f"EXECUTE {entity_id}{label_suffix} params={json.dumps(template_obj)}",
                        "turn_on",
                        {"script_template": template_obj},
                    )
                )
            else:
                actions.append(("EXECUTE", "turn_on", {}))
        elif domain == "cover":
            if granularity == "state_aware":
                verb = "CLOSE" if state.state == "open" else "OPEN"
                actions.append((verb, ACTION_SERVICE_MAP[verb], {}))
            else:
                actions.extend(
                    [("OPEN", "open_cover", {}), ("CLOSE", "close_cover", {})]
                )
        else:
            if granularity == "state_aware":
                verb = "TURN_OFF" if state.state == "on" else "TURN_ON"
                actions.append((verb, ACTION_SERVICE_MAP[verb], {}))
            elif granularity == "compact":
                actions.extend(
                    [("TURN_ON", "turn_on", {}), ("TURN_OFF", "turn_off", {})]
                )
            else:
                actions.extend(
                    [
                        ("TURN_ON", "turn_on", {}),
                        ("TURN_OFF", "turn_off", {}),
                        ("TOGGLE", "toggle", {}),
                    ]
                )

        for verb, service, extra in actions:
            choice = (
                verb
                if verb.startswith("EXECUTE ")
                else f"{verb} {entity_id}{label_suffix}"
            )
            candidates.append(
                (
                    score,
                    choice,
                    {
                        "domain": domain,
                        "service": service,
                        "entity_id": entity_id,
                        "friendly": friendly,
                        **extra,
                    },
                )
            )

    candidates.sort(key=lambda item: (-item[0], item[1]))
    selected = candidates[: max(1, max_choices - 1)]
    choices = ["CHAT"] + [c[1] for c in selected]
    action_map: dict[str, dict[str, Any]] = {"CHAT": {"domain": "chat"}}
    for _, choice_str, meta in selected:
        action_map[choice_str] = meta
    return choices, action_map


async def _call_sys1_openai(
    hass: HomeAssistant,
    api_url: str,
    api_key: str,
    model: str,
    sys_prompt: str,
    user_text: str,
    choices: list[str],
    temperature: float,
    max_tokens: int,
    timeout_s: float,
) -> str:
    """Call OpenAI-compatible System 1 router (e.g., OmniRoute auto/system1-router)."""
    cache_key = ""
    if temperature == 0.0:
        cache_key = json.dumps(
            [api_url, model, sys_prompt, user_text, choices], ensure_ascii=False
        )
        cached = _SYS1_TRIAGE_CACHE.get(cache_key)
        if isinstance(cached, str) and cached:
            return cached
    session = async_get_clientsession(hass)
    url = f"{api_url.rstrip('/')}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    choice_list = "\n".join(f"- {c}" for c in choices)
    payload = {
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "messages": [
            {
                "role": "system",
                "content": (
                    f"{sys_prompt}\n\n"
                    "Respond with ONLY the exact choice string from the list below "
                    "(no punctuation, no explanation).\n"
                    f"CHOICES:\n{choice_list}"
                ),
            },
            {"role": "user", "content": user_text},
        ],
    }
    async with asyncio.timeout(timeout_s):
        async with session.post(url, headers=headers, json=payload) as resp:
            resp.raise_for_status()
            data = await resp.json()
    raw = strip_thinking(
        str(
            ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        )
    ).strip()
    decision = "CHAT"
    if raw in choices:
        decision = raw
    else:
        raw_lower = raw.lower()
        for c in choices:
            if c.lower() == raw_lower or c.lower() in raw_lower:
                decision = c
                break
    if cache_key:
        _SYS1_TRIAGE_CACHE.set(cache_key, decision)
    return decision


async def async_try_system1_preroute(
    hass: HomeAssistant,
    entry: ConfigEntry,
    user_text: str,
    device_id: str | None,
) -> tuple[str | None, dict[str, Any] | None, str, str]:
    """Run System 1 pre-routing. Returns (direct_reply_or_None, action_state_or_None, room, device)."""
    room_ctx, device_ctx = resolve_context(hass, device_id)
    options = entry.options
    api_url = str(options.get(CONF_SYS1_API_URL, DEFAULT_SYS1_API_URL)).strip()
    api_key = str(options.get(CONF_SYS1_API_KEY, "")).strip()
    model = str(options.get(CONF_SYS1_MODEL, DEFAULT_SYS1_MODEL))
    sys1_tpl = str(options.get(CONF_SYS1_PROMPT, DEFAULT_SYS1_PROMPT))
    exposed_only = bool(
        options.get(CONF_DUAL_AI_EXPOSED_ONLY, DEFAULT_DUAL_AI_EXPOSED_ONLY)
    )
    granularity = str(
        options.get(CONF_DUAL_AI_GRANULARITY, DEFAULT_DUAL_AI_GRANULARITY)
    )
    max_choices = int(
        options.get(CONF_DUAL_AI_MAX_CHOICES, DEFAULT_DUAL_AI_MAX_CHOICES)
    )
    temperature = float(options.get(CONF_SYS1_TEMPERATURE, DEFAULT_SYS1_TEMPERATURE))
    max_tokens = int(options.get(CONF_SYS1_MAX_TOKENS, DEFAULT_SYS1_MAX_TOKENS))
    timeout_s = float(options.get(CONF_SYS1_TIMEOUT, DEFAULT_SYS1_TIMEOUT))
    fast_confirm = bool(
        options.get(CONF_DUAL_AI_FAST_CONFIRM, DEFAULT_DUAL_AI_FAST_CONFIRM)
    )

    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    sys1_prompt = sys1_tpl.format(room=room_ctx, device=device_ctx, time=now_str)

    choices, action_map = await _build_choices(
        hass, user_text, room_ctx, exposed_only, granularity, max_choices
    )

    try:
        decision = await _call_sys1_openai(
            hass,
            api_url,
            api_key,
            model,
            sys1_prompt,
            user_text,
            choices,
            temperature,
            max_tokens,
            timeout_s,
        )
    except (TimeoutError, aiohttp.ClientError, Exception) as err:  # noqa: BLE001
        LOGGER.warning(
            "System 1 pre-router failed (%s); escalating to Hermes Agent", err
        )
        return None, None, room_ctx, device_ctx

    action_data = action_map.get(decision, {"domain": "chat"})
    domain = str(action_data.get("domain", "chat"))
    if domain == "chat":
        return None, None, room_ctx, device_ctx

    entity_id = action_data.get("entity_id")
    service = str(action_data.get("service", ""))
    friendly = str(action_data.get("friendly") or entity_id or "")

    if domain == "weather" and entity_id:
        try:
            weather_state = hass.states.get(entity_id)
            daily_forecasts = None
            hourly_forecasts = None
            for f_type in ("daily", "hourly"):
                try:
                    res = await hass.services.async_call(
                        "weather",
                        "get_forecasts",
                        {"entity_id": entity_id, "type": f_type},
                        blocking=True,
                        return_response=True,
                    )
                    if f_type == "daily":
                        daily_forecasts = res
                    else:
                        hourly_forecasts = res
                except Exception as f_err:  # noqa: BLE001
                    LOGGER.debug(
                        "Weather %s forecast failed for %s: %s",
                        f_type,
                        entity_id,
                        f_err,
                    )
            return (
                None,
                {
                    "status": "success",
                    "entity_id": entity_id,
                    "current": weather_state.state if weather_state else "unknown",
                    "daily_forecasts": daily_forecasts,
                    "hourly_forecasts": hourly_forecasts,
                },
                room_ctx,
                device_ctx,
            )
        except Exception as err:  # noqa: BLE001
            LOGGER.warning("Weather fetch failed for %s: %s", entity_id, err)
            return None, {"status": "error", "message": str(err)}, room_ctx, device_ctx

    if domain == "script" and action_data.get("script_template") and entity_id:
        return (
            None,
            {
                "status": "needs_parameters",
                "entity_id": entity_id,
                "script_service": f"script.{entity_id.split('.', 1)[1]}",
                "script_template": action_data["script_template"],
            },
            room_ctx,
            device_ctx,
        )

    if entity_id and service:
        target_state = hass.states.get(entity_id)
        if target_state is None or target_state.state in ("unavailable", "unknown"):
            action_state = {
                "status": "error",
                "message": f"{entity_id} is unavailable.",
            }
            return (
                (f"{friendly} is currently unavailable." if fast_confirm else None),
                action_state,
                room_ctx,
                device_ctx,
            )

        service_data: dict[str, Any] = {"entity_id": entity_id}
        if domain == "light":
            light_attrs = extract_light_attributes(user_text)
            if light_attrs:
                if service == "turn_off" and not re.search(
                    r"\boff\b", user_text.lower()
                ):
                    service = "turn_on"
                if service == "turn_on":
                    service_data.update(light_attrs)
        try:
            await hass.services.async_call(domain, service, service_data, blocking=True)
            action_state = {"status": "success", "action": f"{service} {entity_id}"}
            direct_reply = (
                f"Done: {service.replace('_', ' ')} {friendly}."
                if fast_confirm
                else None
            )
            return direct_reply, action_state, room_ctx, device_ctx
        except Exception as err:  # noqa: BLE001
            LOGGER.warning("Service call %s.%s failed: %s", domain, service, err)
            return None, {"status": "error", "message": str(err)}, room_ctx, device_ctx

    return None, None, room_ctx, device_ctx
