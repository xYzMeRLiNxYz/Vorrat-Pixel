"""Von Hand zählen, auffüllen, abhaken."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import VORRAT
from .entity import DingEntity
from .zentrale import VorratEntry


async def async_setup_entry(hass: HomeAssistant, entry: VorratEntry, hinzu: AddConfigEntryEntitiesCallback) -> None:
    """Anlegen."""
    z = entry.runtime_data
    for k, d in z.wahl.items():
        hinzu([Genommen(z, k, "genommen"), Packung(z, k, "packung")] if d["typ"] == VORRAT else [Erledigt(z, k, "erledigt")], config_subentry_id=k)


class Genommen(DingEntity, ButtonEntity):
    """Einmal verbraucht."""

    plattform = "button"
    _attr_icon = "mdi:minus-circle-outline"

    async def async_press(self) -> None:
        """Abziehen."""
        self.z.nehmen(self.k)


class Packung(DingEntity, ButtonEntity):
    """Neue Packung."""

    plattform = "button"
    _attr_icon = "mdi:package-variant-plus"

    async def async_press(self) -> None:
        """Auffüllen."""
        self.z.bestand_setzen(self.k, self.z.dinge[self.k].packung, dazu=True)


class Erledigt(DingEntity, ButtonEntity):
    """Pflege gemacht."""

    plattform = "button"
    _attr_icon = "mdi:check"

    async def async_press(self) -> None:
        """Von vorn zählen."""
        self.z.erledigt(self.k)
