"""Autopilot decision sensor and state helpers for Hermes Agent."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    CONF_AUTOPILOT_MODE,
    CONF_MANUAL_OVERRIDE_COOLDOWN,
    DEFAULT_AUTOPILOT_MODE,
    DEFAULT_MANUAL_OVERRIDE_COOLDOWN,
)
from .coordinator import HermesAgentDataUpdateCoordinator
from .helpers import get_device_info


class HermesAgentLastAutopilotDecisionSensor(
    CoordinatorEntity[HermesAgentDataUpdateCoordinator], SensorEntity
):
    """Sensor tracking the latest Hermes Autopilot decision and veto status."""

    _attr_has_entity_name = True
    _attr_translation_key = "last_autopilot_decision"
    _attr_name = "Last Autopilot Decision"
    _attr_suggested_object_id = "hermes_last_autopilot_decision"
    _attr_icon = "mdi:robot-happy-outline"

    def __init__(
        self,
        coordinator: HermesAgentDataUpdateCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize last autopilot decision sensor."""
        super().__init__(coordinator)
        self.entry = entry
        self._attr_unique_id = f"{entry.entry_id}_last_autopilot_decision"
        sw_version = coordinator.data.get("version") if coordinator.data else None
        self._attr_device_info = get_device_info(entry, sw_version)
        self._state = "idle"
        self._attributes: dict[str, Any] = {
            "domain": None,
            "mode": entry.options.get(CONF_AUTOPILOT_MODE, DEFAULT_AUTOPILOT_MODE),
            "cooldown_minutes": entry.options.get(
                CONF_MANUAL_OVERRIDE_COOLDOWN, DEFAULT_MANUAL_OVERRIDE_COOLDOWN
            ),
            "allowed": None,
            "vetoed": False,
            "reason": None,
            "action_id": None,
            "pattern_id": None,
            "timestamp": None,
        }

    @property
    def native_value(self) -> str:
        """Return latest decision summary or coordinator autopilot decision."""
        if self.coordinator.data and isinstance(
            self.coordinator.data.get("last_autopilot_decision"), dict
        ):
            remote = self.coordinator.data["last_autopilot_decision"]
            if remote.get("status"):
                return str(remote["status"])
        return self._state

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return structured metadata for the last autopilot decision."""
        if self.coordinator.data and isinstance(
            self.coordinator.data.get("last_autopilot_decision"), dict
        ):
            return {
                **self._attributes,
                **self.coordinator.data["last_autopilot_decision"],
            }
        return dict(self._attributes)

    def record_decision(
        self,
        status: str,
        *,
        domain: str | None = None,
        mode: str | None = None,
        allowed: bool | None = None,
        vetoed: bool = False,
        reason: str | None = None,
        action_id: str | None = None,
        pattern_id: str | None = None,
    ) -> None:
        """Record a new autopilot decision or undo event."""
        self._state = status
        self._attributes = {
            "domain": domain,
            "mode": mode
            or self.entry.options.get(CONF_AUTOPILOT_MODE, DEFAULT_AUTOPILOT_MODE),
            "cooldown_minutes": self.entry.options.get(
                CONF_MANUAL_OVERRIDE_COOLDOWN, DEFAULT_MANUAL_OVERRIDE_COOLDOWN
            ),
            "allowed": allowed,
            "vetoed": vetoed,
            "reason": reason,
            "action_id": action_id,
            "pattern_id": pattern_id,
            "timestamp": datetime.now(UTC).isoformat(),
        }
        if self.hass is not None:
            self.async_write_ha_state()
