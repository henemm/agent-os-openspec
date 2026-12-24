---
spec_file: docs/specs/fast/sync-main-zweig-1550.md
spec_sha256: 28e190765d7af37b38ad0d579145e4125b2f289be2de9af87a6ddf1e9f424b8f
spec_frozen_sha256: 46d0db2126d571a2eb44419b986c3f280bc33771b414e185b7a2a2d7af14ac78
---

# PO-Briefing: sync-main-zweig-1550

- **Spec:** docs/specs/fast/sync-main-zweig-1550.md
- **Issue:** #1550
- **Erstellt:** 2026-12-24

## Was gebaut wird

Das Werkzeug zum Zurückholen des Hauptordners rettet ihn auch von einem schon ausgelieferten Nebenzweig mit harmlosen Resten.

## Sichtbare Änderung

- **Heute:** Steht der Hauptordner auf einem alten Nebenzweig, meldet das Werkzeug nur einen Grund und der Ordner bleibt stecken (iMac).
- **Danach:** Getipptes Zurückholen wechselt selbst auf den Hauptzweig. Reste werden gesichert, die Meldung nennt Wechsel und Sicherungsort.
- **Was wegfällt oder schlechter wird:** Nichts. Bei Abweichung, eigenen Änderungen oder unklarem Zustand bleibt alles unverändert, nichts wird gelöscht.

## Definition of Done

Der Hauptordner auf dem iMac steht nach dem Zurückholen sauber auf dem Hauptzweig, Reste liegen gesichert, und beide Tickets sind geschlossen.

## Wie geprüft wird

Tests mit Wegwerf-Ordnern belegen Rettung, Abweichung, eigene Änderungen und unverändertes automatisches Nachziehen; der echte iMac-Fall wird erst nach Auslieferung geprüft.

## Kritische Anmerkungen

- Ursprungsanfrage (Issue #1550) war hier nicht lesbar; Abgleich nur gegen Spec und Auftragskern, nicht gegen den Ticket-Wortlaut.
- Der echte iMac-Fall hat keinen automatischen Test, nur Abnahme von Hand nach Auslieferung.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
