"""Pool temperature (mirrored from the chosen entity) and CSI."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfTemperature

from .entity import PoolEntity


async def async_setup_entry(hass, entry, async_add_entities):
    tracker = entry.runtime_data
    async_add_entities(
        [TemperatureSensor(tracker, "temperature"), CsiSensor(tracker, "csi")]
    )


class TemperatureSensor(PoolEntity, SensorEntity):
    _attr_name = "Temperature"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.FAHRENHEIT
    _attr_suggested_display_precision = 1

    @property
    def native_value(self):
        return self.tracker.temperature_f


class CsiSensor(PoolEntity, SensorEntity):
    _attr_name = "CSI"
    _attr_icon = "mdi:water-check"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 2

    @property
    def native_value(self):
        return self.tracker.csi
