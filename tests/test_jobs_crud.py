"""Unit tests for Hermes Agent Cron/Job CRUD, calendar, and OmniRoute bridge."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.hermes_agent.calendar import (
    HermesJobsCalendar,
    _parse_job_event,
)
from custom_components.hermes_agent.const import (
    DATA_CLIENT,
    DATA_COORDINATOR,
    DOMAIN,
    SERVICE_CREATE_JOB,
    SERVICE_DELETE_JOB,
    SERVICE_LIST_JOBS,
    SERVICE_UPDATE_JOB,
)
from custom_components.hermes_agent.jobs_service import (
    async_register_job_crud_services,
    async_unload_job_crud_services,
    read_omniroute_briefing,
)
from custom_components.hermes_agent.sensor import (
    _format_jobs_extra,
    _next_scheduled_job,
)


def test_parse_job_event_skips_paused_and_invalid() -> None:
    assert (
        _parse_job_event({"paused": True, "next_run": "2026-12-20T15:00:00Z"}) is None
    )
    assert (
        _parse_job_event({"enabled": False, "next_run": "2026-12-20T15:00:00Z"}) is None
    )
    assert _parse_job_event({"name": "No date"}) is None
    assert _parse_job_event({"name": "Bad date", "next_run": "not-a-date"}) is None

    ev = _parse_job_event(
        {
            "id": "job-1",
            "name": "Morning Briefing",
            "schedule": "0 7 * * *",
            "prompt": "Summarize today",
            "next_run": "2026-12-21T07:00:00Z",
        }
    )
    assert ev is not None
    assert ev.summary == "Morning Briefing"
    assert ev.uid == "job-1"
    assert "0 7 * * *" in (ev.description or "")


@pytest.mark.asyncio
async def test_calendar_filters_events_by_range() -> None:
    now = datetime(2026, 12, 20, 14, 0, tzinfo=UTC)
    coord = MagicMock()
    coord.data = {
        "version": "1.0.3",
        "jobs": [
            {
                "id": "j1",
                "name": "Soon",
                "next_run": (now + timedelta(hours=1)).isoformat(),
            },
            {
                "id": "j2",
                "name": "Later",
                "next_run": (now + timedelta(days=10)).isoformat(),
            },
        ],
    }
    entry = SimpleNamespace(entry_id="e1", data={})
    cal = HermesJobsCalendar(coord, entry)
    assert cal.event is not None
    assert cal.event.summary == "Soon"

    window = await cal.async_get_events(MagicMock(), now, now + timedelta(days=2))
    assert len(window) == 1
    assert window[0].summary == "Soon"


def test_read_omniroute_briefing_graceful_when_missing_or_live() -> None:
    hass = MagicMock()
    hass.states.async_all.return_value = [
        SimpleNamespace(
            entity_id="sensor.omniroute_gateway_home_briefing",
            state="unavailable",
            attributes={},
        )
    ]
    assert read_omniroute_briefing(hass) is None

    hass.states.async_all.return_value = [
        SimpleNamespace(
            entity_id="sensor.omniroute_gateway_home_briefing",
            state="Alles ruhig",
            attributes={
                "summary": "2°C draußen, 3 Lichter an.",
                "priority": "ok",
                "suggested_actions": [{"title": "Rollladen zu"}],
                "anomalies": [],
            },
        )
    ]
    res = read_omniroute_briefing(hass)
    assert res is not None
    assert res["headline"] == "Alles ruhig"
    assert res["priority"] == "ok"


@pytest.mark.asyncio
async def test_register_and_invoke_job_crud_services() -> None:
    handlers = {}
    hass = MagicMock()
    hass.services.has_service.side_effect = lambda dom, name: (dom, name) in handlers
    hass.services.async_register.side_effect = lambda dom, name, fn, **kw: (
        handlers.__setitem__((dom, name), fn)
    )
    hass.services.async_remove.side_effect = lambda dom, name: handlers.pop(
        (dom, name), None
    )

    client = MagicMock()
    client.async_create_job = AsyncMock(return_value={"id": "j1"})
    client.async_update_job = AsyncMock(return_value={"id": "j1", "enabled": False})
    client.async_delete_job = AsyncMock(return_value={"ok": True})
    client.async_get_jobs = AsyncMock(return_value=[{"id": "j1"}])
    coord = MagicMock()
    coord.async_request_refresh = AsyncMock()

    entry = SimpleNamespace(entry_id="e1", data={})
    hass.config_entries.async_entries.return_value = [entry]
    hass.data = {DOMAIN: {"e1": {DATA_CLIENT: client, DATA_COORDINATOR: coord}}}

    async_register_job_crud_services(hass)
    assert (DOMAIN, SERVICE_CREATE_JOB) in handlers
    assert (DOMAIN, SERVICE_UPDATE_JOB) in handlers
    assert (DOMAIN, SERVICE_DELETE_JOB) in handlers
    assert (DOMAIN, SERVICE_LIST_JOBS) in handlers

    created = await handlers[(DOMAIN, SERVICE_CREATE_JOB)](
        SimpleNamespace(data={"name": "Daily", "schedule": "0 8 * * *", "prompt": "Hi"})
    )
    assert created["id"] == "j1"
    assert coord.async_request_refresh.await_count == 1

    updated = await handlers[(DOMAIN, SERVICE_UPDATE_JOB)](
        SimpleNamespace(data={"job_id": "j1", "enabled": False})
    )
    assert updated["enabled"] is False

    listed = await handlers[(DOMAIN, SERVICE_LIST_JOBS)](SimpleNamespace(data={}))
    assert listed["count"] == 1

    deleted = await handlers[(DOMAIN, SERVICE_DELETE_JOB)](
        SimpleNamespace(data={"job_id": "j1"})
    )
    assert deleted["ok"] is True

    async_unload_job_crud_services(hass)
    assert not handlers


def test_jobs_summary_truncation_and_next_scheduled_job() -> None:
    many = [
        {
            "id": f"j{i}",
            "name": f"Job {i}",
            "schedule": "0 * * * *",
            "next_run": f"2026-12-21T{i % 24:02d}:00:00Z",
        }
        for i in range(30)
    ]
    extra = _format_jobs_extra(many)
    assert extra["jobs_total"] == 30
    assert len(extra["jobs_summary"]) == 25
    assert extra["jobs_truncated"] is True

    assert _next_scheduled_job([]) == "None"
    assert (
        _next_scheduled_job(
            [
                {
                    "id": "a",
                    "name": "Paused",
                    "paused": True,
                    "next_run": "2026-12-20T01:00:00Z",
                },
                {"id": "b", "name": "Later", "next_run": "2026-12-22T10:00:00Z"},
                {"id": "c", "name": "Soonest", "next_run": "2026-12-21T06:00:00Z"},
            ]
        )
        == "Soonest"
    )
