"""Diagnose zum Herunterladen. Namen stehen nicht drin."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import CONF_LISTE, CONF_NAME
from .zentrale import VorratEntry

GEHEIM = {CONF_NAME}

NICHT_GELADEN = {"hinweis": "Die Integration ist gerade nicht geladen."}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: VorratEntry) -> dict[str, Any]:
    """Alles, was man zur Fehlersuche braucht."""
    raus: dict[str, Any] = {
        "zeit": dt_util.now().isoformat(),
        "allgemein": dict(entry.data),
        "eintraege": {k: {"typ": s.subentry_type} | async_redact_data(dict(s.data), GEHEIM) for k, s in entry.subentries.items()},
    }
    if (z := getattr(entry, "runtime_data", None)) is None:
        return raus | NICHT_GELADEN
    return raus | {
        "liste_da": hass.states.get(liste) is not None if (liste := entry.data.get(CONF_LISTE)) else None,
        "stand": z.diagnose(),
    }
