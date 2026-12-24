"""Test notify platform and Bot API 9.x service forwarding in ha-hermes-agent."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.hermes_agent.client import HermesAgentClient
from custom_components.hermes_agent.const import (
    CANONICAL_TOPICS,
    DATA_CLIENT,
    DATA_COORDINATOR,
    DOMAIN,
    TRIAGE_TIERS,
)
from custom_components.hermes_agent.notify import (
    HermesAgentNotifyEntity,
    async_delegate_notification,
    async_setup_entry,
)
from custom_components.hermes_agent.service_schemas import NOTIFY_SCHEMA


async def test_notify_setup_and_send(hass, mock_config_entry):
    """Test notify platform setup and send_message."""
    mock_coordinator = MagicMock()
    mock_client = MagicMock()
    mock_client.async_send_notification = AsyncMock()

    hass.data[DOMAIN] = {
        mock_config_entry.entry_id: {
            DATA_COORDINATOR: mock_coordinator,
            DATA_CLIENT: mock_client,
        }
    }

    added_entities = []
    await async_setup_entry(
        hass,
        mock_config_entry,
        lambda entities: added_entities.extend(entities),
    )

    assert len(added_entities) == 1
    notify_entity = added_entities[0]
    assert isinstance(notify_entity, HermesAgentNotifyEntity)
    assert notify_entity.unique_id == f"{mock_config_entry.entry_id}_notify"

    # Send notification with Bot API 9.x attributes
    await notify_entity.async_send_message(
        "<b>Alert</b>",
        title="Alert",
        data={
            "topic": "qa",
            "tag": "ci:repo",
            "replace_tag": True,
            "triage_tier": "normal",
            "expandable_details": "Trace details",
            "copy_buttons": [{"label": "Copy", "copy_text": "abc"}],
            "checklist": [{"text": "Step 1", "checked": False}],
            "effect": "confetti",
        },
    )
    mock_client.async_send_notification.assert_called_once()
    kwargs = mock_client.async_send_notification.call_args.kwargs
    assert kwargs["topic"] == "qa"
    assert kwargs["tag"] == "ci:repo"
    assert kwargs["replace_tag"] is True
    assert kwargs["triage_tier"] == "normal"
    assert kwargs["feedback"] is True
    assert kwargs["parse_mode"] == "HTML"
    assert kwargs["expandable_details"] == "Trace details"
    assert kwargs["copy_buttons"] == [{"label": "Copy", "copy_text": "abc"}]
    assert kwargs["checklist"] == [{"text": "Step 1", "checked": False}]
    assert kwargs["effect"] == "confetti"


def test_notify_schema_all_canonical_topics_and_tiers():
    """Verify NOTIFY_SCHEMA accepts all 10 canonical topics and 3 triage tiers."""
    assert len(CANONICAL_TOPICS) == 10
    assert set(CANONICAL_TOPICS) == {
        "infra",
        "code",
        "smarthome",
        "comms",
        "qa",
        "finance",
        "devices",
        "commute",
        "janitor",
        "assistant",
    }
    assert TRIAGE_TIERS == ("urgent", "normal", "digest")

    if callable(NOTIFY_SCHEMA):
        for topic in CANONICAL_TOPICS:
            for tier in TRIAGE_TIERS:
                parsed = NOTIFY_SCHEMA(
                    {
                        "message": "Hallo",
                        "topic": topic,
                        "triage_tier": tier,
                        "tag": f"test:{topic}",
                    }
                )
                assert parsed["topic"] == topic
                assert parsed["triage_tier"] == tier
                assert parsed["parse_mode"] == "HTML"
                assert parsed["replace_tag"] is True
    else:
        # conftest.py stubs voluptuous.Schema as identity returning raw dict
        assert NOTIFY_SCHEMA["topic"] == CANONICAL_TOPICS
        assert NOTIFY_SCHEMA["triage_tier"] == TRIAGE_TIERS
        for field in (
            "tag",
            "replace_tag",
            "expandable_details",
            "copy_buttons",
            "checklist",
            "feedback",
            "effect",
            "parse_mode",
        ):
            assert field in NOTIFY_SCHEMA


@pytest.mark.asyncio
async def test_client_send_notification_bot_api_9_payload():
    """Verify HermesAgentClient serializes Bot API 9.x fields in payload & data."""
    session = MagicMock()
    mock_resp = AsyncMock()
    mock_resp.status = 200
    mock_resp.json = AsyncMock(return_value={"ok": True, "message_id": 42})
    session.post.return_value.__aenter__.return_value = mock_resp

    client = HermesAgentClient(session, "http://127.0.0.1:8642", "tok")
    res = await client.async_send_notification(
        message="Build ok",
        title="CI",
        topic="code",
        tag="ci:owner/repo",
        replace_tag=True,
        triage_tier="normal",
        expandable_details="Logs line 1",
        copy_buttons=[{"label": "SHA", "copy_text": "deadbeef"}],
        checklist=[{"text": "Deploy", "checked": True}],
        effect="fire",
        parse_mode="HTML",
    )
    assert res["ok"] is True
    sent_json = session.post.call_args.kwargs["json"]
    assert sent_json["topic"] == "code"
    assert sent_json["tag"] == "ci:owner/repo"
    assert sent_json["replace_tag"] is True
    assert sent_json["triage_tier"] == "normal"
    assert sent_json["feedback"] is True
    assert sent_json["parse_mode"] == "HTML"
    assert sent_json["data"]["expandable_details"] == "Logs line 1"
    assert sent_json["data"]["copy_buttons"][0]["copy_text"] == "deadbeef"
    assert sent_json["data"]["checklist"][0]["checked"] is True
    assert sent_json["data"]["effect"] == "fire"


@pytest.mark.asyncio
async def test_notify_delegates_to_aegisbot_smart_notify(hass, mock_config_entry):
    """Verify outbound notifications delegate to aegisbot.smart_notify when registered."""
    mock_coordinator = MagicMock()
    mock_client = MagicMock()
    mock_client.async_send_notification = AsyncMock()

    hass.services.has_service = MagicMock(
        side_effect=lambda domain, svc: (domain, svc) == ("aegisbot", "smart_notify")
    )
    hass.services.async_call = AsyncMock(return_value={"ok": True, "message_id": 77})

    entity = HermesAgentNotifyEntity(mock_coordinator, mock_client, mock_config_entry)
    entity.hass = hass

    await entity.async_send_message(
        "<b>Door open</b>",
        title="Security",
        data={
            "topic": "smarthome",
            "tag": "door:front",
            "triage_tier": "urgent",
            "effect": "fire",
        },
    )
    hass.services.async_call.assert_awaited_once()
    svc_domain, svc_name, payload = hass.services.async_call.call_args.args
    assert (svc_domain, svc_name) == ("aegisbot", "smart_notify")
    assert payload["topic"] == "smarthome"
    assert payload["tag"] == "door:front"
    assert payload["triage_tier"] == "urgent"
    assert payload["effect"] == "fire"
    mock_client.async_send_notification.assert_not_called()

    # Direct helper delegation also returns AegisBot response
    res = await async_delegate_notification(
        hass,
        mock_client,
        message="Direct notify",
        topic="infra",
        triage_tier="normal",
    )
    assert res["delegated_to"] == "aegisbot.smart_notify"
    assert res["message_id"] == 77
    mock_client.async_send_notification.assert_not_called()
