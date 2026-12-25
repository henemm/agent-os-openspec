---
spec_file: docs/specs/fast/close-self-1574.md
spec_sha256: 19426525bedc41af4d23313efd4c47d5cfb2a0a48b72c2ebb0d4aec43abe302b
spec_frozen_sha256: 0b1e910bd61fbc3b352c0c8a51a24ba64b528b554126a686527c9a590f128b2c
---

# PO-Briefing: close-self-1574

- **Spec:** docs/specs/fast/close-self-1574.md
- **Issue:** #1574
- **Erstellt:** 2026-12-25

## Was gebaut wird

Fertige Sitzungen schließen sich mit einem einzigen Befehl selbst, auch auf dem Server ohne App-Fenster.

## Sichtbare Änderung

- **Heute:** Auf dem Server bleibt eine fertige Sitzung als „done“ stehen, weil das Schließen ein App-Fenster braucht.
- **Danach:** Die Sitzung ruft am Ende den neuen Befehl auf und ist nach etwa 10 Sekunden verschwunden, auf jedem Rechner.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Die Tests für Auswahl des Schließwegs und Hinweistexte sind grün; der Echtbeleg auf dem Server folgt nach Veröffentlichung.

## Wie geprüft wird

Tests simulieren die Fälle (mit/ohne App, allein/mit Untersitzungen); das echte Verschwinden auf dem Server wird erst nachgelagert belegt.

## Kritische Anmerkungen

- Echtbeleg auf dem Server und Änderung der globalen Regel sind nachgelagert; das Issue bleibt bis dahin offen.
- Übergabe-Schließen der Vorgängerin bleibt unverändert; begründet, weil es eine fremde Sitzung schließt.
- Der Test prüft nur die Länge des Start-Hinweises, nicht, dass die übrigen Texte den Befehl nennen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
