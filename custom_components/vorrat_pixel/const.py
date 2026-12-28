"""Feste Werte."""

DOMAIN = "vorrat_pixel"
NAME = "Vorrat Pixel"
VORRAT = "vorrat"
PFLEGE = "pflege"

CONF_LISTE = "einkaufsliste"
CONF_UHR = "melden_ab"
CONF_NAME = "name"
CONF_QUELLEN = "zaehlt_mit"
CONF_ARTEN = "meldungen"
CONF_EINHEIT = "einheit"
CONF_PACKUNG = "packung"
CONF_MENGE = "je_mal"
CONF_BESTAND = "bestand"
CONF_KNAPP = "knapp_ab"
CONF_NACH = "nach"
CONF_GEZAEHLT = "gezaehlt"
# Wann das Formular gespeichert wurde. Nur dann gelten die Werte daraus, sonst zählt der laufende Stand.
CONF_STAND = "stand"

MELDUNGEN = {VORRAT: ["knapp", "leer"], PFLEGE: ["faellig"]}
