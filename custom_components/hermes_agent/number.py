"""Number platform for Hermes Agent integration."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    CONF_MANUAL_OVERRIDE_COOLDOWN,
    DATA_COORDINATOR,
    DEFAULT_MANUAL_OVERRIDE_COOLDOWN,
    DOMAIN,
)
from .coordinator import HermesAgentDataUpdateCoordinator
from .helpers import get_device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Hermes Agent number entities from config entry."""
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator: HermesAgentDataUpdateCoordinator = data[DATA_COORDINATOR]
    async_add_entities([HermesAgentManualOverrideCooldownNumber(coordinator, entry)])


class HermesAgentManualOverrideCooldownNumber(
    CoordinatorEntity[HermesAgentDataUpdateCoordinator], NumberEntity
):
    """Number entity controlling manual override cooldown in minutes."""

    _attr_has_entity_name = True
    _attr_translation_key = "manual_override_cooldown"
    _attr_name = "Manual Override Cooldown"
    _attr_suggested_object_id = "hermes_manual_override_cooldown"
    _attr_icon = "mdi:timer-pause-outline"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_min_value = 0.0
    _attr_native_max_value = 240.0
    _attr_native_step = 5.0
    _attr_native_unit_of_measurement = "min"
    _attr_mode = NumberMode.BOX

    def __init__(
        self,
        coordinator: HermesAgentDataUpdateCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize manual override cooldown number entity."""
        super().__init__(coordinator)
        self.entry = entry
        self._attr_unique_id = f"{entry.entry_id}_manual_override_cooldown"
        sw_version = coordinator.data.get("version") if coordinator.data else None
        self._attr_device_info = get_device_info(entry, sw_version)

    @property
    def native_value(self) -> float:
        """Return configured manual override cooldown in minutes."""
        raw = self.entry.options.get(
            CONF_MANUAL_OVERRIDE_COOLDOWN, DEFAULT_MANUAL_OVERRIDE_COOLDOWN
        )
        try:
            val = float(raw)
        except (TypeError, ValueError):
            val = float(DEFAULT_MANUAL_OVERRIDE_COOLDOWN)
        return max(0.0, min(240.0, val))

    async def async_set_native_value(self, value: float) -> None:
        """Persist updated manual override cooldown in config entry options."""
        clamped = max(0, min(240, round(float(value))))
        new_options = dict(self.entry.options)
        new_options[CONF_MANUAL_OVERRIDE_COOLDOWN] = clamped
        self.hass.config_entries.async_update_entry(self.entry, options=new_options)
        self.async_write_ha_state()
