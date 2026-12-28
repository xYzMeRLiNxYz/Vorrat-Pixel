"""Gemeinsames aller Entitäten."""

from __future__ import annotations

from typing import Any

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.util import slugify

from .const import CONF_NAME, DOMAIN, NAME
from .zentrale import Zentrale


class DingEntity(Entity):
    """Hängt an einem Vorrat oder einer Pflege."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    plattform: str

    def __init__(self, z: Zentrale, k: str, schluessel: str) -> None:
        """Name und Kennung."""
        self.z, self.k = z, k
        d = z.wahl[k]
        self.entity_id = f"{self.plattform}.{d['typ']}_{slugify(d[CONF_NAME])}_{schluessel}"
        self._attr_translation_key = schluessel
        self._attr_unique_id = f"{k}_{schluessel}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, k)}, name=d[CONF_NAME], manufacturer=NAME, model=d["typ"].capitalize())

    async def async_added_to_hass(self) -> None:
        """Zuhören."""
        await super().async_added_to_hass()
        self.async_on_remove(self.z.zuhoeren(self.k, self._los))

    @callback
    def _los(self, art: str | None, daten: dict[str, Any]) -> None:
        if art is None:
            self.async_write_ha_state()
