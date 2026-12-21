"""Pool Chemistry integration."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import DOMAIN, VERSION
from .tracker import PoolTracker
from .websocket import async_register_commands

PLATFORMS = [Platform.NUMBER, Platform.SENSOR]
PANEL_PATH = "pool-chemistry"
STATIC_URL = f"/{DOMAIN}_static"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    tracker = PoolTracker(hass, entry)
    await tracker.async_load()
    entry.runtime_data = tracker

    # Static paths and websocket commands cannot be unregistered: do it once.
    if DOMAIN not in hass.data:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "frontend"), False)]
        )
        async_register_commands(hass)
        hass.data[DOMAIN] = True

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    for unsubscribe in tracker.async_start():
        entry.async_on_unload(unsubscribe)
    entry.async_on_unload(entry.add_update_listener(_async_reload))

    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_PATH,
        webcomponent_name="pool-chemistry-panel",
        module_url=f"{STATIC_URL}/panel.js?v={VERSION}",
        sidebar_title="Pool",
        sidebar_icon="mdi:pool",
        require_admin=False,
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await entry.runtime_data.async_save()
    frontend.async_remove_panel(hass, PANEL_PATH)
    return True


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
