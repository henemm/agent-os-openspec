# Mini-Spec: cockpit-auslastung (Issue #1262)

Das Cockpit zeigt, wie ausgelastet iMac, MacBook Pro und Server sind, damit der PO ohne
Rückfrage sieht, wo noch Platz für eine neue Sitzung ist. Gewählt: Variante B (Tabelle, eine
Zeile je Rechner); Wortlaut und Varianten stehen als Kommentar am Issue #1262, Entwurf in
`docs/artifacts/cockpit-auslastung-1262/`.

## Scope

- In: Messung als eigenes Skript, Tabelle im Cockpit, Einbindung in `installation.json`,
  Tests, Anleitung `docs/bedienung.md`, CHANGELOG, Versions-Bump.
- Out: der neue Dirigent (#1151 bis #1153), Eingriffe in die rechte Ansicht (#1314, #1297),
  Änderung der Ortswahl (`--ort`) oder der Sperr-Regel.

## Was ändert sich

- **Neu `core/hooks/dirigent_auslastung.py`**: `auslastung(cfg, messung)` ist rein und
  liefert je Rechner `{plaetze, prozent, druck, erreichbar, sperre}`; `prozent` ist
  `round(load / kerne * 100)` oder `null`. Die Sperre kommt aus `dirigent_rechner.sperren`
  (Druck kritisch oder Load >= Kerne), nicht aus einer zweiten Regel. Aufruf als Skript
  (`python3 dirigent_auslastung.py`) druckt dieses Ergebnis als JSON; Quellen sind
  `dirigent_rechner.laden()` und `dirigent_messung.messen`. Das Skript wirft nie (leere
  Ausgabe `{}` bei Fehler).
- **Neu `core/herdr-app/openspec-cockpit/auslastung.js`** (eingetragen in `DATEIEN` von
  `scripts/herdr_app_cockpit.py`): `zeilen(messung, sitzungen, jetzt, letzter)` rechnet je
  Rechner Belegt (Sitzungen am Rechner), arbeitend/wartend/ruhend und den Zustand aus.
  Zustand: nicht erreichbar -> `aus`; Sperre -> `ausgelastet`; belegt >= Plätze -> `voll`;
  sonst `frei`. Sitzungen mit Plätzen 0 belegen nichts.
- **`main.js`**: nur minimale Einbindung: alle 60 s das Skript per `exec` rufen (Pfad aus
  `installation.json`, dort beim Einrichten abgelegt), Ergebnis samt Zeitpunkt merken,
  Tabelle im Cockpit-Fuß statt der bisherigen Rechnerzahlen anzeigen.
- **Sichtbare Texte (wörtlich aus dem PO-Beschluss):** Überschrift „Auslastung der Rechner ·
  gemessen vor N s“; Spalten Rechner, Plätze, Prozessor, Speicher, Sitzungen, Zustand;
  Zustände `frei`, `voll` (mit „N ruhende belegen Plätze“, wenn ruhende Sitzungen da sind),
  `ausgelastet` (mit „Prozessor über Grenze“ bzw. „Speicher kritisch“); nicht erreichbar:
  graue Zeile „nicht erreichbar, letzter Stand vor N Min.“ mit dem zuletzt gemessenen Wert.
- Klick auf eine Zeile zeigt die Sitzungen dieses Rechners (vorhandener Filter).

## Acceptance Criteria

- **AC-1:** `auslastung()` liefert je Rechner Plätze, Prozent (load/kerne), Speicherdruck,
  Erreichbarkeit und Sperre; ein Rechner mit Load >= Kerne oder Druck kritisch ist gesperrt.
- **AC-2:** Das Skript antwortet mit den Zahlen von `dirigent_rechner.sperren`; Anzeige und
  `sitzung-starten.sh --ort` sperren denselben Rechner, belegt im Echtvergleich.
- **AC-3:** `zeilen()` zählt Belegt, arbeitend, wartend und ruhend je Rechner aus den
  Sitzungen und setzt den Zustand nach der Reihenfolge aus, ausgelastet, voll, frei.
- **AC-4:** Ein nicht erreichbarer Rechner erscheint als graue Zeile mit dem letzten Stand
  und dem Alter in Minuten; ein Messfehler lässt die Tabelle nicht verschwinden.
- **AC-5:** Fällt das Skript aus oder fehlt der Pfad, bleibt das Cockpit benutzbar und zeigt
  die bisherigen Rechnerzahlen statt der Tabelle.
- **AC-6:** Die Tabelle erscheint im Cockpit mit den Texten aus dem PO-Beschluss, hell und
  dunkel, und nutzt `main.js` nur für die Einbindung.

## Test Plan

- Python: `tests/test_dirigent_auslastung_1262.py` (Prozent, Sperre, kaputte Eingaben, Skript-Ausgabe).
- Cockpit: `tests/test_herdr_app_cockpit_1262.py` im Muster von `test_herdr_app_cockpit_1282.py`
  (node-Harness) für `zeilen()` und die Einbindung; Simulator-Lauf im echten Cockpit ist
  Sache des Leitstands (kein Fenster auf dem MacBook Pro).

## Definition of Done

- Alle Acceptance Criteria durch Tests belegt (erst rot, dann grün), Suite grün.
- Version, CHANGELOG und `docs/bedienung.md` im selben PR; vor Auslieferung auf neuesten `origin/main` rebasen.
- Echtvergleich: Anzeige gegen `sitzung-starten.sh --ort` im Abschlusskommentar am Issue.
