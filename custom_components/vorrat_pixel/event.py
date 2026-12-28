"""Meldungen, zum Beispiel für einen Push."""

from __future__ import annotations

from typing import Any

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import MELDUNGEN
from .entity import DingEntity
from .zentrale import VorratEntry, Zentrale


async def async_setup_entry(hass: HomeAssistant, entry: VorratEntry, hinzu: AddConfigEntryEntitiesCallback) -> None:
    """Anlegen."""
    z = entry.runtime_data
    for k in z.wahl:
        hinzu([Meldung(z, k, "meldung")], config_subentry_id=k)


class Meldung(DingEntity, EventEntity):
    """Wird knapp, ist leer, steht an."""

    plattform = "event"
    _attr_icon = "mdi:bell-ring-outline"

    def __init__(self, z: Zentrale, k: str, schluessel: str) -> None:
        """Je nach Art."""
        super().__init__(z, k, schluessel)
        self._attr_event_types = MELDUNGEN[z.wahl[k]["typ"]]

    @callback
    def _los(self, art: str | None, daten: dict[str, Any]) -> None:
        if art is not None:
            self._trigger_event(art, daten)
            self.async_write_ha_state()
