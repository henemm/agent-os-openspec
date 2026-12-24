---
spec_file: docs/specs/fast/sync-main-zweig-1550.md
spec_sha256: d0bfb4a92a2ee639b38f79c046c42f1d46e05cdb732c976885de6c6be0c57d2f
spec_frozen_sha256: 0159f95f07cf3c7b3ba81f33c7bfc93c2168bbf3f3801043c505f93e25752e8a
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
