"""Base entity."""

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .tracker import PoolTracker


class PoolEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, tracker: PoolTracker, key: str) -> None:
        self.tracker = tracker
        self.key = key
        self._attr_unique_id = f"{DOMAIN}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, "pool")},
            name="Pool",
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.tracker.async_add_listener(self.async_write_ha_state))
