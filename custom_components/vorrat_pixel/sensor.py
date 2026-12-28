"""Was man sieht."""

from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import VORRAT
from .entity import DingEntity
from .zentrale import VorratEntry


async def async_setup_entry(hass: HomeAssistant, entry: VorratEntry, hinzu: AddConfigEntryEntitiesCallback) -> None:
    """Anlegen."""
    z = entry.runtime_data
    for k, d in z.wahl.items():
        neu: list[SensorEntity] = [Status(z, k, "status")]
        neu += [Reicht(z, k, "reicht"), Leer(z, k, "leer_am")] if d["typ"] == VORRAT else [Noch(z, k, "noch")]
        hinzu(neu, config_subentry_id=k)


class Status(DingEntity, SensorEntity):
    """Wie dringend, dazu alles für die Kachel."""

    plattform = "sensor"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["gut", "bald", "faellig"]
    _unrecorded_attributes = frozenset({
        "typ", "name", "automatisch", "noch", "nach", "gezaehlt", "zuletzt", "knopf", "bestand", "einheit", "packung", "reicht", "leer_am",
        "auf_liste", "bestand_id", "packung_id",
    })

    @property
    def icon(self) -> str:
        """Je Art."""
        return "mdi:package-variant" if self.z.wahl[self.k]["typ"] == VORRAT else "mdi:broom"

    @property
    def native_value(self) -> str:
        """Stand."""
        return self.z.status(self.k)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Für die Kachel."""
        return self.z.bild(self.k)


class Reicht(DingEntity, SensorEntity):
    """Durchgänge."""

    plattform = "sensor"
    _attr_icon = "mdi:counter"

    @property
    def native_value(self) -> int:
        """So oft noch."""
        return self.z.dinge[self.k].reicht()


class Leer(DingEntity, SensorEntity):
    """Geschätzt."""

    plattform = "sensor"
    _attr_device_class = SensorDeviceClass.DATE
    _attr_icon = "mdi:calendar-alert"

    @property
    def native_value(self) -> date | None:
        """Datum."""
        return self.z.dinge[self.k].leer_am(self.z.heute)


class Noch(DingEntity, SensorEntity):
    """Durchgänge bis zur Pflege."""

    plattform = "sensor"
    _attr_icon = "mdi:counter"

    @property
    def native_value(self) -> int:
        """So viele noch."""
        return self.z.dinge[self.k].noch()
