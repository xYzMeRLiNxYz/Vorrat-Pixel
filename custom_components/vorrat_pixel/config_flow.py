"""Formulare: einmal die Einkaufsliste, dann je Vorrat und je Pflege eins."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, ConfigSubentryFlow, SubentryFlowResult
from homeassistant.core import callback
from homeassistant.helpers import selector as sel
from homeassistant.util import dt as dt_util
import voluptuous as vol

from . import const as c


def _zahl(von: float, bis: float, einheit: str | None = None, schritt: float | str = 1) -> sel.NumberSelector:
    d = sel.NumberSelectorConfig(min=von, max=bis, step=schritt, mode=sel.NumberSelectorMode.BOX)
    if einheit:
        d["unit_of_measurement"] = einheit
    return sel.NumberSelector(d)


ALLGEMEIN = vol.Schema({
    vol.Optional(c.CONF_LISTE): sel.EntitySelector(sel.EntitySelectorConfig(filter=sel.EntityFilterSelectorConfig(domain="todo"))),
    vol.Required(c.CONF_UHR, default=10): _zahl(6, 20, "Uhr"),
})
ZAEHLEN = {
    vol.Optional(c.CONF_QUELLEN, default=list): sel.EntitySelector(sel.EntitySelectorConfig(
        filter=sel.EntityFilterSelectorConfig(domain=["event", "button", "input_button"]), multiple=True
    )),
    vol.Optional(c.CONF_ARTEN, default=["fertig"]): sel.TextSelector(sel.TextSelectorConfig(multiple=True)),
}
FORMULAR = {
    c.VORRAT: vol.Schema({
        vol.Required(c.CONF_NAME): str,
        vol.Required(c.CONF_BESTAND): _zahl(0, 1000000, schritt="any"),
        vol.Required(c.CONF_EINHEIT, default="Stück"): sel.SelectSelector(
            sel.SelectSelectorConfig(options=["Stück", "g", "ml", "Portionen"], custom_value=True, mode=sel.SelectSelectorMode.DROPDOWN)
        ),
        vol.Required(c.CONF_PACKUNG): _zahl(0, 1000000, schritt="any"),
        vol.Required(c.CONF_MENGE, default=1): _zahl(0, 100000, schritt="any"),
        vol.Required(c.CONF_KNAPP, default=5): _zahl(0, 1000),
        **ZAEHLEN,
    }),
    c.PFLEGE: vol.Schema({
        vol.Required(c.CONF_NAME): str,
        vol.Required(c.CONF_NACH): _zahl(1, 100000),
        vol.Required(c.CONF_GEZAEHLT, default=0): _zahl(0, 100000),
        **ZAEHLEN,
    }),
}


def _stand(d: dict[str, Any]) -> dict[str, Any]:
    return d | {c.CONF_STAND: dt_util.utcnow().isoformat()}


class VorratFlow(ConfigFlow, domain=c.DOMAIN):
    """Einkaufsliste und Uhrzeit."""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Die Liste ist freiwillig."""
        if user_input is not None:
            return self.async_create_entry(title=c.NAME, data=user_input)
        return self.async_show_form(step_id="user", data_schema=ALLGEMEIN)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Andere Liste oder Uhrzeit."""
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            return self.async_update_and_abort(entry, data=user_input)
        return self.async_show_form(step_id="reconfigure", data_schema=self.add_suggested_values_to_schema(ALLGEMEIN, entry.data))

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry: ConfigEntry) -> dict[str, type[ConfigSubentryFlow]]:
        """Vorräte und Pflege."""
        return {c.VORRAT: VorratSub, c.PFLEGE: PflegeSub}


class _Sub(ConfigSubentryFlow):
    """Gemeinsames beider Formulare."""

    typ: str

    def _pruefen(self, d: dict[str, Any]) -> dict[str, str]:
        d[c.CONF_NAME] = d[c.CONF_NAME].strip()
        if not d[c.CONF_NAME]:
            return {c.CONF_NAME: "name"}
        return {k: "groesser_null" for k in (c.CONF_PACKUNG, c.CONF_MENGE) if k in d and d[k] <= 0}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Alles auf einer Seite."""
        fehler: dict[str, str] = {}
        if user_input is not None and not (fehler := self._pruefen(user_input)):
            return self.async_create_entry(title=user_input[c.CONF_NAME], data=_stand(user_input))
        return self.async_show_form(step_id="user", data_schema=self.add_suggested_values_to_schema(FORMULAR[self.typ], user_input), errors=fehler)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Mit dem Stand von jetzt."""
        entry, sub, fehler = self._get_entry(), self._get_reconfigure_subentry(), {}
        if user_input is not None and not (fehler := self._pruefen(user_input)):
            return self.async_update_and_abort(entry, sub, title=user_input[c.CONF_NAME], data=_stand(user_input))
        vor = user_input or dict(sub.data) | {c.CONF_NAME: sub.title}
        if user_input is None and (z := getattr(entry, "runtime_data", None)) and (x := z.dinge.get(sub.subentry_id)):
            feld = c.CONF_BESTAND if self.typ == c.VORRAT else c.CONF_GEZAEHLT
            vor[feld] = getattr(x, feld)
        return self.async_show_form(step_id="reconfigure", data_schema=self.add_suggested_values_to_schema(FORMULAR[self.typ], vor), errors=fehler)


class VorratSub(_Sub):
    """Etwas, das weniger wird."""

    typ = c.VORRAT


class PflegeSub(_Sub):
    """Etwas, das nach so vielen Durchgängen ansteht."""

    typ = c.PFLEGE
