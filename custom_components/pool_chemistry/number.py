"""Manually entered chemistry readings."""

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.util import dt as dt_util

from .const import MEASURED
from .entity import PoolEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(PoolNumber(entry.runtime_data, key) for key in MEASURED)


class PoolNumber(PoolEntity, NumberEntity):
    _attr_mode = NumberMode.BOX

    def __init__(self, tracker, key):
        super().__init__(tracker, key)
        info = MEASURED[key]
        self._attr_name = info["name"]
        self._attr_native_unit_of_measurement = info["unit"]
        self._attr_native_min_value = info["min"]
        self._attr_native_max_value = info["max"]
        self._attr_native_step = info["step"]

    @property
    def native_value(self):
        return self.tracker.latest(self.key)[0]

    @property
    def extra_state_attributes(self):
        timestamp = self.tracker.latest(self.key)[1]
        return {
            "last_measured": None
            if timestamp is None
            else dt_util.utc_from_timestamp(timestamp).isoformat()
        }

    async def async_set_native_value(self, value: float) -> None:
        await self.tracker.async_record(self.key, value)
