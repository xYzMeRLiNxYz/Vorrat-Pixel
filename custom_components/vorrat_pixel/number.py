"""Bestand, von Hand änderbar."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_EINHEIT, VORRAT
from .entity import DingEntity
from .zentrale import VorratEntry, Zentrale


async def async_setup_entry(hass: HomeAssistant, entry: VorratEntry, hinzu: AddConfigEntryEntitiesCallback) -> None:
    """Anlegen."""
    z = entry.runtime_data
    for k, d in z.wahl.items():
        if d["typ"] == VORRAT:
            hinzu([Bestand(z, k, "bestand")], config_subentry_id=k)


class Bestand(DingEntity, NumberEntity):
    """Was noch da ist."""

    plattform = "number"
    _attr_icon = "mdi:package-variant"
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 0
    _attr_native_max_value = 1000000
    _attr_native_step = 0.01

    def __init__(self, z: Zentrale, k: str, schluessel: str) -> None:
        """Einheit aus dem Formular."""
        super().__init__(z, k, schluessel)
        self._attr_native_unit_of_measurement = z.wahl[k][CONF_EINHEIT]

    @property
    def native_value(self) -> float:
        """Menge."""
        return self.z.dinge[self.k].bestand

    async def async_set_native_value(self, value: float) -> None:
        """Nachgezählt."""
        self.z.bestand_setzen(self.k, value)
