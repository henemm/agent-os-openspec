# Adversary Dialog — fix-1127-ticket-spalte-randfaelle
Spec: docs/specs/fast/ticket-spalte-randfaelle-1127.md
Datum: 2026-12-18

## Checkliste
- [x] **AC-1:** installation.json wird zuletzt gelöscht, zweiter Lauf räumt auf.
  Code reference: scripts/herdr_app_leiste.py:134
- [x] **AC-2:** Symlink als Mod-Ordner: nur der Link wird entfernt.
  Code reference: scripts/herdr_app_leiste.py:132
- [x] **AC-3:** Formfehler in settings.json zählen als nicht gesetzt.
  Code reference: scripts/herdr_app_leiste.py:65
- [x] **AC-4:** options-Formfehler: `Fehler: …`, Exit 1, nichts geändert.
  Code reference: scripts/herdr_app_leiste.py:62
- [x] **AC-5:** step aus Object.prototype zeigt Rohtext.
  Code reference: core/herdr-app/openspec-tickets/modell.js:46
- [x] **AC-6:** Labels ohne Text brechen die Karte nicht ab.
  Code reference: core/herdr-app/openspec-tickets/modell.js:38

## Dialog

### Runde 1
**Adversary:** Bestandstests und neue Tests (103) ausgeführt; je AC einen Beweis gefordert.
**Implementierer:** 103 passed, 0 failed (docs/artifacts/fix-1127-ticket-spalte-randfaelle/green-targeted.txt).

### Runde 2
**Adversary:** 44 eigene Gegenproben: gemischter Mod-Ordner mit Symlinks (auch kaputt), settings layouts null/Zahl/Liste/Text, options null/Liste/Einträge ohne Objekt, choices defekt, step toString/__proto__/constructor, Labels false/0/Liste/Objekt.
**Implementierer:** Alle Proben ohne Traceback und mit erwartetem Ergebnis; Normalfall unverändert. Runde 3: Randfund F001 (LOW, außerhalb der Spec): choices-Eintrag ohne `value` kann `default: null` setzen, nur bei beschädigter main.json; vorher Traceback, also kein Rückschritt, bleibt offen.
  Code reference: scripts/herdr_app_leiste.py:70

## Herkunft der Vorbedingungen

Kein Sprachprofil, keine verdächtigen Zeilen.

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:fef3ff7c20ac524842c3b9e2d01e1ee60223d727778e1af8c9a36c68746fa3d2  core/herdr-app/openspec-tickets/modell.js
- sha256:948ac3c15139c3d3dfca8e8bc6d638aeb5f89e32cfde1ac4c42e5dc98bf7999a  scripts/herdr_app_leiste.py

## Prüfbasis

- base: f234740d07a3af5fb7b90627f848d829db49d950
- blob:c4a6ab8a9684d33b4032e37c54a1453011d423eb  core/herdr-app/openspec-tickets/modell.js
- blob:eddc10b66f771e27064a7cab7ad4524c221b287c  scripts/herdr_app_leiste.py
- fp:b72cab17020c1e2a0896ae46f40bd3e1a1270ac5aec833ee64da1ae5bb6617b7  core/herdr-app/openspec-tickets/modell.js
- fp:c84e70d1aa9dfb1d7eeaa779c83e59652b43a131cbc67413c755c574f434b8e9  scripts/herdr_app_leiste.py
