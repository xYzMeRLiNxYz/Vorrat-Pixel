"""Vorrat Pixel: Verbrauchsmaterial und Pflege, die sich selbst mitzählen."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .zentrale import VorratEntry, Zentrale, ablage

PLATFORMS = [Platform.BUTTON, Platform.EVENT, Platform.NUMBER, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: VorratEntry) -> bool:
    """Einrichten."""
    z = Zentrale(hass, entry)
    await z.starten()
    entry.runtime_data = z
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    z.melden()
    entry.async_on_unload(entry.add_update_listener(_neu_laden))
    return True


async def _neu_laden(hass: HomeAssistant, entry: VorratEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: VorratEntry) -> bool:
    """Abmelden."""
    if ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await entry.runtime_data.sichern()
    return ok


async def async_remove_entry(hass: HomeAssistant, entry: VorratEntry) -> None:
    """Beim Löschen auch den Stand entfernen."""
    await ablage(hass, entry.entry_id).async_remove()
