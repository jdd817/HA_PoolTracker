"""Websocket API used by the dashboard."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .const import CSI_TARGET, DOMAIN, MEASURED, TEMPERATURE_REFERENCE_F


@callback
def async_register_commands(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_data)
    websocket_api.async_register_command(hass, ws_undo)


def _tracker(hass, connection, msg):
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        connection.send_error(msg["id"], "not_loaded", "Pool Chemistry is not set up")
        return None
    return entries[0].runtime_data


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/data"})
@callback
def ws_data(hass, connection, msg):
    if (tracker := _tracker(hass, connection, msg)) is None:
        return
    registry = er.async_get(hass)

    def entity_id(platform, key):
        return registry.async_get_entity_id(platform, DOMAIN, f"{DOMAIN}_{key}")

    series = []
    for key, info in MEASURED.items():
        value, timestamp = tracker.latest(key)
        series.append(
            {
                "key": key,
                "name": info["name"],
                "unit": info["unit"],
                "entity_id": entity_id("number", key),
                "min": info["min"],
                "max": info["max"],
                "step": info["step"],
                "target": info["target"],
                "measured": True,
                "value": value,
                "last_measured": timestamp,
                "history": tracker.measurements[key],
            }
        )
    for key, name, column, current, target in (
        ("temperature", "Temperature", 1, tracker.temperature_f, TEMPERATURE_REFERENCE_F),
        ("csi", "CSI", 2, tracker.csi, CSI_TARGET),
    ):
        series.append(
            {
                "key": key,
                "name": name,
                "unit": "°F" if key == "temperature" else None,
                "entity_id": entity_id("sensor", key),
                "target": target,
                "measured": False,
                "value": current,
                "history": [[s[0], s[column]] for s in tracker.samples if s[column] is not None],
            }
        )
    connection.send_result(
        msg["id"], {"series": series, "source_entity": tracker.source_entity}
    )


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/undo", vol.Required("key"): vol.In(list(MEASURED))}
)
@websocket_api.async_response
async def ws_undo(hass, connection, msg):
    if (tracker := _tracker(hass, connection, msg)) is None:
        return
    await tracker.async_undo(msg["key"])
    connection.send_result(msg["id"])
