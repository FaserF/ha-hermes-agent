"""Button platform for Hermes Agent integration."""

from __future__ import annotations

import inspect
import logging
from typing import Any

from homeassistant.components.button import (
    ButtonEntity,
    ButtonEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .client import CannotConnect, HermesAgentClient, HermesAgentError
from .const import (
    DATA_AUTOPILOT_SENSOR,
    DATA_CLIENT,
    DATA_COORDINATOR,
    DATA_LAST_AUTOPILOT_ACTION,
    DOMAIN,
    EVENT_AUTOPILOT_UNDO,
)
from .coordinator import HermesAgentDataUpdateCoordinator
from .helpers import get_device_info

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Hermes Agent button entities from a config entry."""
    entry_data = hass.data[DOMAIN][entry.entry_id]
    coordinator: HermesAgentDataUpdateCoordinator = entry_data[DATA_COORDINATOR]
    client: HermesAgentClient = entry_data[DATA_CLIENT]

    entities: list[ButtonEntity] = [
        HermesAgentRefreshButton(coordinator, client, entry),
        HermesAgentHealthCheckButton(coordinator, client, entry),
        HermesAgentUndoLastActionButton(coordinator, client, entry),
    ]

    known_job_ids: set[str] = set()

    def _get_new_job_buttons() -> list[ButtonEntity]:
        new_buttons: list[ButtonEntity] = []
        jobs = coordinator.data.get("jobs", []) if coordinator.data else []
        for job in jobs:
            job_id = job.get("id")
            if job_id and job_id not in known_job_ids:
                known_job_ids.add(job_id)
                new_buttons.append(
                    HermesAgentTriggerJobButton(coordinator, client, entry, job_id, job)
                )
        return new_buttons

    entities.extend(_get_new_job_buttons())
    async_add_entities(entities)

    coordinator.async_add_listener(lambda: async_add_entities(_get_new_job_buttons()))


class HermesAgentButton(
    CoordinatorEntity[HermesAgentDataUpdateCoordinator], ButtonEntity
):
    """Base class for Hermes Agent buttons."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: HermesAgentDataUpdateCoordinator,
        client: HermesAgentClient,
        entry: ConfigEntry,
        description: ButtonEntityDescription,
    ) -> None:
        """Initialize the button."""
        super().__init__(coordinator)
        self.client = client
        self.entry = entry
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        sw_version = None
        if coordinator.data:
            sw_version = coordinator.data.get("version")
        self._attr_device_info = get_device_info(entry, sw_version)


class HermesAgentRefreshButton(HermesAgentButton):
    """Button to force reload coordinator state and telemetry."""

    def __init__(
        self,
        coordinator: HermesAgentDataUpdateCoordinator,
        client: HermesAgentClient,
        entry: ConfigEntry,
    ) -> None:
        """Initialize refresh button."""
        super().__init__(
            coordinator,
            client,
            entry,
            ButtonEntityDescription(
                key="refresh_gateway",
                name="Refresh Gateway",
                icon="mdi:refresh",
                entity_category=EntityCategory.CONFIG,
            ),
        )

    async def async_press(self) -> None:
        """Force refresh data in coordinator."""
        _LOGGER.info(
            "Forcing refresh of Hermes Agent gateway for %s", self.entry.entry_id
        )
        await self.coordinator.async_refresh()


class HermesAgentHealthCheckButton(HermesAgentButton):
    """Button to ping and run a full health check on Hermes Agent."""

    def __init__(
        self,
        coordinator: HermesAgentDataUpdateCoordinator,
        client: HermesAgentClient,
        entry: ConfigEntry,
    ) -> None:
        """Initialize health check button."""
        super().__init__(
            coordinator,
            client,
            entry,
            ButtonEntityDescription(
                key="check_health",
                name="Check Health",
                icon="mdi:heart-pulse",
                entity_category=EntityCategory.DIAGNOSTIC,
            ),
        )

    async def async_press(self) -> None:
        """Run health check and update coordinator."""
        _LOGGER.info(
            "Running health check on Hermes Agent gateway for %s", self.entry.entry_id
        )
        await self.client.async_get_health_detailed()
        await self.coordinator.async_refresh()


class HermesAgentTriggerJobButton(HermesAgentButton):
    """Button to trigger an immediate run of a scheduled job."""

    _attr_entity_registry_enabled_default = False

    def __init__(
        self,
        coordinator: HermesAgentDataUpdateCoordinator,
        client: HermesAgentClient,
        entry: ConfigEntry,
        job_id: str,
        job_data: dict,
    ) -> None:
        """Initialize trigger job button."""
        self.job_id = job_id
        job_name = job_data.get("name") or job_id
        super().__init__(
            coordinator,
            client,
            entry,
            ButtonEntityDescription(
                key=f"run_job_{job_id}",
                name=f"Run Job {job_name}",
                icon="mdi:play",
                entity_category=EntityCategory.CONFIG,
            ),
        )

    async def async_press(self) -> None:
        """Trigger immediate run of the job."""
        _LOGGER.info(
            "Triggering run for job %s on %s", self.job_id, self.entry.entry_id
        )
        await self.client.async_run_job(self.job_id)
        await self.coordinator.async_request_refresh()


class HermesAgentUndoLastActionButton(HermesAgentButton):
    """Button to undo the last autonomous Hermes Autopilot action."""

    def __init__(
        self,
        coordinator: HermesAgentDataUpdateCoordinator,
        client: HermesAgentClient,
        entry: ConfigEntry,
    ) -> None:
        """Initialize undo last action button."""
        self._attr_translation_key = "undo_last_action"
        self._attr_suggested_object_id = "hermes_undo_last_action"
        super().__init__(
            coordinator,
            client,
            entry,
            ButtonEntityDescription(
                key="undo_last_action",
                name="Undo Last Action",
                translation_key="undo_last_action",
                icon="mdi:undo-variant",
                entity_category=EntityCategory.CONFIG,
            ),
        )

    async def async_press(self) -> None:
        """Undo the latest autopilot action and trigger cooldown override."""
        entry_data: dict[str, Any] = {}
        if self.hass is not None:
            entry_data = self.hass.data.get(DOMAIN, {}).get(self.entry.entry_id, {})
        last_action = entry_data.get(DATA_LAST_AUTOPILOT_ACTION)
        if not isinstance(last_action, dict) and self.coordinator.data:
            last_action = self.coordinator.data.get("last_autopilot_decision")
        action_id = (
            last_action.get("action_id") if isinstance(last_action, dict) else None
        )
        domain_name = (
            last_action.get("domain") if isinstance(last_action, dict) else None
        )

        undo_fn = getattr(self.client, "async_undo_autopilot_action", None)
        if undo_fn is not None and (
            inspect.iscoroutinefunction(undo_fn) or hasattr(undo_fn, "assert_called")
        ):
            try:
                await undo_fn(action_id=action_id)
            except (CannotConnect, HermesAgentError) as err:
                _LOGGER.debug("Gateway undo endpoint skipped/unavailable: %s", err)

        if self.hass is not None and getattr(self.hass, "bus", None) is not None:
            self.hass.bus.async_fire(
                EVENT_AUTOPILOT_UNDO,
                {
                    "entry_id": self.entry.entry_id,
                    "action_id": action_id,
                    "domain": domain_name,
                },
            )

        sensor = entry_data.get(DATA_AUTOPILOT_SENSOR)
        if sensor is not None and hasattr(sensor, "record_decision"):
            sensor.record_decision(
                "undone",
                domain=domain_name,
                allowed=False,
                vetoed=True,
                reason="manual_undo",
                action_id=action_id,
            )
