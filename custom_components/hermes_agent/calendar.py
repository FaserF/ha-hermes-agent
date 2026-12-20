"""Calendar platform exposing scheduled Hermes Agent Cron jobs."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DATA_COORDINATOR, DOMAIN
from .coordinator import HermesAgentDataUpdateCoordinator
from .helpers import get_device_info


def _parse_job_event(job: dict[str, Any]) -> CalendarEvent | None:
    """Convert a Hermes job dict with next_run into a CalendarEvent."""
    if not isinstance(job, dict):
        return None
    if job.get("paused") is True or job.get("enabled") is False:
        return None

    raw_ts = job.get("next_run") or job.get("next_run_at") or job.get("nextRun")
    if not raw_ts or not isinstance(raw_ts, str):
        return None

    try:
        dt = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
    except ValueError:
        return None

    title = str(job.get("name") or job.get("id") or "Hermes Job")
    schedule = str(job.get("schedule") or job.get("cron") or "")
    prompt = str(job.get("prompt") or "")
    desc_parts = [p for p in (f"Schedule: {schedule}" if schedule else "", prompt) if p]
    return CalendarEvent(
        summary=title,
        start=dt,
        end=dt + timedelta(minutes=15),
        description="\n".join(desc_parts) or None,
        uid=str(job.get("id") or title),
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Hermes Agent calendar entity."""
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator: HermesAgentDataUpdateCoordinator = data[DATA_COORDINATOR]
    async_add_entities([HermesJobsCalendar(coordinator, entry)])


class HermesJobsCalendar(
    CoordinatorEntity[HermesAgentDataUpdateCoordinator], CalendarEntity
):
    """Calendar listing upcoming scheduled Hermes Agent Cron runs."""

    _attr_has_entity_name = True
    _attr_name = "Scheduled Jobs"
    _attr_translation_key = "jobs_calendar"
    _attr_icon = "mdi:calendar-clock"

    def __init__(
        self,
        coordinator: HermesAgentDataUpdateCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize the jobs calendar."""
        super().__init__(coordinator)
        self.entry = entry
        self._attr_unique_id = f"{entry.entry_id}_jobs_calendar"
        sw_version = coordinator.data.get("version") if coordinator.data else None
        self._attr_device_info = get_device_info(entry, sw_version)

    def _get_events(self) -> list[CalendarEvent]:
        data = self.coordinator.data or {}
        jobs = data.get("jobs") or []
        events: list[CalendarEvent] = []
        for job in jobs:
            ev = _parse_job_event(job)
            if ev is not None:
                events.append(ev)
        events.sort(key=lambda e: e.start)
        return events

    @property
    def event(self) -> CalendarEvent | None:
        """Return the next upcoming scheduled job event."""
        events = self._get_events()
        return events[0] if events else None

    async def async_get_events(
        self,
        hass: HomeAssistant,
        start_date: datetime,
        end_date: datetime,
    ) -> list[CalendarEvent]:
        """Return job events within [start_date, end_date]."""
        return [
            ev
            for ev in self._get_events()
            if isinstance(ev.start, datetime)
            and isinstance(ev.end, datetime)
            and ev.end >= start_date
            and ev.start <= end_date
        ]
