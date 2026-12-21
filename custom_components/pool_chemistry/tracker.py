"""Holds measurement history and derives temperature and CSI."""

from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
from math import isfinite

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT, UnitOfTemperature
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import TemperatureConverter

from .chemistry import calculate_csi
from .const import CONF_TEMPERATURE_ENTITY, DOMAIN, MEASURED

SAMPLE_INTERVAL = timedelta(hours=1)
# An unchanged temperature/CSI is only re-recorded this often.
MAX_SAMPLE_GAP_S = 6 * 3600


class PoolTracker:
    """State shared by the entities and the dashboard."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.source_entity: str = entry.options.get(
            CONF_TEMPERATURE_ENTITY, entry.data[CONF_TEMPERATURE_ENTITY]
        )
        self._store: Store = Store(hass, 1, f"{DOMAIN}.history")
        # key -> [[unix seconds, value], ...]
        self.measurements: dict[str, list] = {key: [] for key in MEASURED}
        # [[unix seconds, temp F | None, csi | None], ...]
        self.samples: list = []
        self._listeners: list[Callable[[], None]] = []

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        for key in MEASURED:
            self.measurements[key] = data.get("measurements", {}).get(key, [])
        self.samples = data.get("samples", [])

    async def async_save(self) -> None:
        await self._store.async_save(self._data())

    def _data(self) -> dict:
        return {"measurements": self.measurements, "samples": self.samples}

    @callback
    def async_start(self) -> list[CALLBACK_TYPE]:
        """Follow the temperature source; return the unsubscribe callbacks."""
        unsubscribers = [
            async_track_state_change_event(
                self.hass, [self.source_entity], self._source_changed
            ),
            async_track_time_interval(self.hass, self._interval, SAMPLE_INTERVAL),
        ]
        self._sample()
        return unsubscribers

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> CALLBACK_TYPE:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def latest(self, key: str) -> tuple[float | None, float | None]:
        """Return (value, unix timestamp) of the newest measurement."""
        if not self.measurements[key]:
            return None, None
        timestamp, value = self.measurements[key][-1]
        return value, timestamp

    @property
    def temperature_f(self) -> float | None:
        state = self.hass.states.get(self.source_entity)
        if state is None:
            return None
        try:
            value = float(state.state)
            if not isfinite(value):
                return None
            unit = state.attributes.get(
                ATTR_UNIT_OF_MEASUREMENT, self.hass.config.units.temperature_unit
            )
            return TemperatureConverter.convert(value, unit, UnitOfTemperature.FAHRENHEIT)
        except (ValueError, TypeError, KeyError, AttributeError, HomeAssistantError):
            return None

    @property
    def csi(self) -> float | None:
        return calculate_csi(
            self.latest("ph")[0],
            self.temperature_f,
            self.latest("calcium_hardness")[0],
            self.latest("total_alkalinity")[0],
            self.latest("cya")[0],
        )

    async def async_record(self, key: str, value: float) -> None:
        self.measurements[key].append([dt_util.utcnow().timestamp(), value])
        self._sample(force=True)
        self._notify()
        await self.async_save()

    async def async_undo(self, key: str) -> None:
        """Remove the newest measurement, for correcting a typo."""
        if not self.measurements[key]:
            return
        removed_at = self.measurements[key].pop()[0]
        # Drop the CSI sample that was taken because of the removed value.
        self.samples = [s for s in self.samples if abs(s[0] - removed_at) > 1]
        self._sample(force=True)
        self._notify()
        await self.async_save()

    @callback
    def _source_changed(self, _event) -> None:
        self._notify()
        # Record the first reading promptly; after that, hourly.
        if not self.samples:
            self._sample()

    @callback
    def _interval(self, _now) -> None:
        self._sample()
        self._notify()

    @callback
    def _sample(self, force: bool = False) -> None:
        temp = self.temperature_f
        if temp is None:
            return
        temp = round(temp, 1)
        csi = self.csi
        now = dt_util.utcnow().timestamp()
        if not force and self.samples:
            last_time, last_temp, last_csi = self.samples[-1]
            if (last_temp, last_csi) == (temp, csi) and now - last_time < MAX_SAMPLE_GAP_S:
                return
        self.samples.append([now, temp, csi])
        self._store.async_delay_save(self._data, 60)

    @callback
    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()
