# Vorrat Pixel 1.1.0

Verbrauchsmaterial und Pflege, die sich selbst mitzählen: Tabs, Waschmittel, Katzenstreu, Flusensieb.
Läuft komplett lokal und braucht keine Zusatzpakete.

## Einbauen
1. Im Marketplace (früher HACS) `https://github.com/xYzMeRLiNxYz/Vorrat-Pixel` als eigenes Repository hinzufügen, Kategorie Integration, und herunterladen.
   Von Hand geht es auch: Ordner `vorrat_pixel` nach `/config/custom_components/` kopieren.
2. Home Assistant neu starten.
3. Einstellungen → Geräte & Dienste → Integration hinzufügen → „Vorrat Pixel“.
4. „Vorrat hinzufügen“ oder „Pflege hinzufügen“.

## Gut zu wissen
- **Automatisch zählen:** Bei „Zählt mit bei“ die Meldung eines Geräts wählen, zum Beispiel aus dem [Geräte-Wächter](https://github.com/xYzMeRLiNxYz/Geraete-waechter). Jedes „fertig“ ist ein Mal.
- **Von Hand zählen:** mit dem Knopf „Eins genommen“ oder einem eigenen Taster.
- **Einkaufsliste:** Was knapp wird, kommt einmal drauf, außer es steht schon da. „Neue Packung“ füllt auf.
- **Leer etwa am:** wird geschätzt, sobald es drei Entnahmen über mindestens eine Woche gibt.
- **Neustart:** Wird ein Gerät genau dann fertig, während Home Assistant neu startet, kann ein Durchgang fehlen. Dann den Bestand von Hand anpassen.

## Für Automationen
`event.vorrat_<name>_meldung` mit `knapp` und `leer` (dazu `name`, `reicht`, `auf_liste`).
`event.pflege_<name>_meldung` mit `faellig`, danach jede Woche (dazu `name`, `durchgaenge`, `knopf`).

## Fehlersuche
Bei der Integration unter ⋮ „Diagnose herunterladen“. Drin stehen Einstellungen und Stand, aber keine Namen.

## Lizenz
MIT, siehe `LICENSE`.
