"""Zählt mit und führt Buch."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime
import logging
from typing import Any

from homeassistant.components.todo import DOMAIN as TODO, TodoListEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE
from homeassistant.core import CoreState, Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later, async_track_state_change_event, async_track_time_change
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
import voluptuous as vol

from . import const as c
from .rechnen import Pflege, Vorrat

_LOGGER = logging.getLogger(__name__)
BIS_UHR = 21
WARTEN = 15
LAUFEND = {Vorrat: ("bestand", "tage", "bestellt", "gemeldet"), Pflege: ("gezaehlt", "zuletzt", "gemeldet")}

type VorratEntry = ConfigEntry[Zentrale]


def ablage(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Wo der Stand liegt."""
    return Store(hass, 1, f"{c.DOMAIN}.{entry_id}", private=True)


def zeitpunkt(s: State | None) -> str | None:
    """Letzte Meldung oder letzter Knopfdruck, vergleichbar als Text in UTC."""
    z = dt_util.parse_datetime(s.state) if s else None
    return dt_util.as_utc(z).isoformat(timespec="milliseconds") if z else None


class Zentrale:
    """Eine je Einrichtung."""

    def __init__(self, hass: HomeAssistant, entry: VorratEntry) -> None:
        """Vorräte und Pflege aus den Formularen."""
        self.hass, self.entry = hass, entry
        self._ablage = ablage(hass, entry.entry_id)
        self.wahl = {k: dict(s.data) | {c.CONF_NAME: s.title, "typ": s.subentry_type} for k, s in entry.subentries.items()}
        self.dinge: dict[str, Vorrat | Pflege] = {}
        self._gesehen: dict[str, dict[str, str | None]] = {}
        self._hoerer: dict[str, list[Callable[[str | None, dict[str, Any]], None]]] = {}
        self._kauft: set[str] = set()

    @property
    def heute(self) -> date:
        """Heute hier."""
        return dt_util.now().date()

    async def starten(self) -> None:
        """Alten Stand holen und zuhören."""
        alt = await self._ablage.async_load() or {}
        for k, d in self.wahl.items():
            a = alt.get(k, {})
            if d["typ"] == c.VORRAT:
                x: Vorrat | Pflege = Vorrat(d[c.CONF_MENGE], d[c.CONF_PACKUNG], int(d[c.CONF_KNAPP]), d[c.CONF_BESTAND])
                x.tage = a.get("tage", [])
            else:
                x = Pflege(int(d[c.CONF_NACH]), int(d.get(c.CONF_GEZAEHLT) or 0), a.get("zuletzt"))
            if a.get("stand") == d[c.CONF_STAND]:
                for n in LAUFEND[type(x)]:
                    setattr(x, n, a[n])
            self.dinge[k] = x
            # Eine neue Quelle zählt erst ab jetzt, eine bekannte holt die letzte verpasste Meldung nach
            bekannt = a.get("gesehen", {})
            self._gesehen[k] = {e: bekannt[e] if e in bekannt else zeitpunkt(self.hass.states.get(e)) for e in d.get(c.CONF_QUELLEN, [])}
            for e in self._gesehen[k]:
                self._zaehlen(k, e, self.hass.states.get(e))
        quellen = {e for g in self._gesehen.values() for e in g}
        ab = self.entry.async_on_unload
        ab(async_track_state_change_event(self.hass, list(quellen), self._gemeldet))
        ab(async_track_time_change(self.hass, self._stunde, minute=0, second=5))
        await self.sichern()

    @callback
    def melden(self) -> None:
        """Kurz nach dem Start zum ersten Mal, danach stündlich."""
        self.entry.async_on_unload(async_at_started(self.hass, self._nach_start))

    @callback
    def _nach_start(self, hass: HomeAssistant) -> None:
        # HA legt die Entitäten erst nach dem Einrichten an, so lange hört noch niemand zu
        self.entry.async_on_unload(async_call_later(hass, WARTEN, self._stunde))

    async def sichern(self) -> None:
        """Stand ablegen."""
        await self._ablage.async_save({
            k: {n: getattr(x, n) for n in LAUFEND[type(x)]} | {"stand": self.wahl[k][c.CONF_STAND], "gesehen": self._gesehen[k]}
            for k, x in self.dinge.items()
        })

    def diagnose(self) -> dict[str, Any]:
        """Stand für die Fehlersuche."""
        return {
            k: {n: getattr(x, n) for n in LAUFEND[type(x)]} | {
                "reicht": x.reicht() if isinstance(x, Vorrat) else None,
                "quellen": {e: {"gezaehlt_bis": g, "jetzt": s.state if (s := self.hass.states.get(e)) else None} for e, g in self._gesehen[k].items()},
            }
            for k, x in self.dinge.items()
        }

    # ---- Zählen

    @callback
    def _zaehlen(self, k: str, e: str, s: State | None) -> bool:
        """Ein Durchgang, falls die Meldung neu ist und passt."""
        z, alt = zeitpunkt(s), self._gesehen[k][e]
        if z is None or (alt is not None and z < alt):
            return False
        arten = self.wahl[k].get(c.CONF_ARTEN) or []
        passt = s.domain != "event" or not arten or s.attributes.get("event_type") in arten  # type: ignore[union-attr]
        if z == alt or not passt:
            # „alt“ bleibt stehen: Zwei Meldungen können dieselbe Millisekunde haben
            return False
        self._gesehen[k][e] = z
        self.dinge[k].nehmen(self.heute)
        return True

    @callback
    def _gemeldet(self, ereignis: Event[EventStateChangedData]) -> None:
        e = ereignis.data["entity_id"]
        for k, g in self._gesehen.items():
            if e in g and self._zaehlen(k, e, ereignis.data["new_state"]):
                self._geaendert(k)

    # ---- Zuhören

    @callback
    def zuhoeren(self, k: str, wer: Callable[[str | None, dict[str, Any]], None]) -> Callable[[], None]:
        """Bei Änderungen (None) und Meldungen Bescheid bekommen."""
        self._hoerer.setdefault(k, []).append(wer)
        return lambda: self._hoerer[k].remove(wer)

    @callback
    def _bescheid(self, k: str, art: str | None = None, daten: dict[str, Any] | None = None) -> None:
        for wer in list(self._hoerer.get(k, [])):
            wer(art, daten or {})

    @callback
    def _geaendert(self, k: str) -> None:
        self._pruefen(k)
        self._bescheid(k)
        self.entry.async_create_task(self.hass, self.sichern(), "sichern")

    # ---- Bedienen

    @callback
    def nehmen(self, k: str) -> None:
        """Von Hand gezählt."""
        self.dinge[k].nehmen(self.heute)
        self._geaendert(k)

    @callback
    def bestand_setzen(self, k: str, menge: float, dazu: bool = False) -> None:
        """Nachgezählt, oder neue Packung."""
        x = self.dinge[k]
        x.bestand = round(menge + (x.bestand if dazu else 0), 3)
        self._geaendert(k)

    @callback
    def erledigt(self, k: str) -> None:
        """Pflege gemacht."""
        self.dinge[k].erledigt(self.heute)
        self._geaendert(k)

    # ---- Melden

    @callback
    def _stunde(self, jetzt: datetime) -> None:
        """Stündlich, damit nichts verloren geht."""
        for k in self.dinge:
            self._pruefen(k)
            self._bescheid(k)
        self.entry.async_create_task(self.hass, self.sichern(), "sichern")

    @callback
    def _pruefen(self, k: str) -> None:
        x, d = self.dinge[k], self.wahl[k]
        # Beim Neuladen hört kurz niemand zu, dann erst beim nächsten Mal
        if self.hass.state is not CoreState.running or not self._hoerer.get(k):
            return
        tagsueber = int(self.entry.data.get(c.CONF_UHR, 10)) <= dt_util.now().hour < BIS_UHR
        if isinstance(x, Pflege):
            if tagsueber and (art := x.melden(self.heute)):
                self._bescheid(k, art, {"name": d[c.CONF_NAME], "durchgaenge": x.gezaehlt, "knopf": self._id("button", k, "erledigt")})
            return
        if x.stufe == 0:
            x.bestellt = False
        elif not x.bestellt and self.entry.data.get(c.CONF_LISTE) and k not in self._kauft:
            self._kauft.add(k)
            self.entry.async_create_task(self.hass, self._einkaufen(k), "einkaufen")
        if tagsueber and (art := x.melden()):
            self._bescheid(k, art, {"name": d[c.CONF_NAME], "reicht": x.reicht(), "auf_liste": bool(self.entry.data.get(c.CONF_LISTE))})

    async def _einkaufen(self, k: str) -> None:
        """Einmal je Engpass auf die Liste. Klappt es nicht, wird es stündlich neu versucht."""
        liste, name = self.entry.data[c.CONF_LISTE], self.wahl[k][c.CONF_NAME]
        try:
            await self._auf_liste(liste, name)
        except (HomeAssistantError, vol.Invalid) as err:
            _LOGGER.warning("„%s“ kam nicht auf die Einkaufsliste %s: %s", name, liste, err or type(err).__name__)
            return
        finally:
            self._kauft.discard(k)
        self.dinge[k].bestellt = True
        await self.sichern()
        self._bescheid(k)

    async def _auf_liste(self, liste: str, name: str) -> None:
        s = self.hass.states.get(liste)
        if s is None or s.state == STATE_UNAVAILABLE:
            raise HomeAssistantError("die Liste ist nicht erreichbar")
        ziel = {ATTR_ENTITY_ID: liste}
        da = await self.hass.services.async_call(TODO, "get_items", {"status": ["needs_action"]}, target=ziel, blocking=True, return_response=True)
        if any(str(x.get("summary", "")).casefold() == name.casefold() for x in da.get(liste, {}).get("items", [])):
            return
        daten = {"item": name}
        if s.attributes.get("supported_features", 0) & TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM:
            daten["description"] = "geht zur Neige"
        await self.hass.services.async_call(TODO, "add_item", daten, target=ziel, blocking=True)

    # ---- Anzeigen

    def _id(self, plattform: str, k: str, schluessel: str) -> str | None:
        return er.async_get(self.hass).async_get_entity_id(plattform, c.DOMAIN, f"{k}_{schluessel}")

    def status(self, k: str) -> str:
        """Wie dringend?"""
        x = self.dinge[k]
        return ("gut", "bald", "faellig")[x.stufe] if isinstance(x, Vorrat) else "gut" if x.noch() else "faellig"

    def bild(self, k: str) -> dict[str, Any]:
        """Alles für die Kachel."""
        x, d = self.dinge[k], self.wahl[k]
        allgemein = {"typ": d["typ"], "name": d[c.CONF_NAME], "automatisch": bool(d.get(c.CONF_QUELLEN))}
        if isinstance(x, Pflege):
            return allgemein | {"noch": x.noch(), "nach": x.nach, "gezaehlt": x.gezaehlt, "zuletzt": x.zuletzt, "knopf": self._id("button", k, "erledigt")}
        leer = x.leer_am(self.heute)
        return allgemein | {
            "bestand": x.bestand, "einheit": d[c.CONF_EINHEIT], "packung": x.packung, "reicht": x.reicht(), "leer_am": leer and leer.isoformat(),
            "auf_liste": x.bestellt, "bestand_id": self._id("number", k, "bestand"), "packung_id": self._id("button", k, "packung"),
            "knopf": self._id("button", k, "genommen"),
        }
