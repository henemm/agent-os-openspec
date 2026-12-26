---
spec_file: docs/specs/chore-1664-plugin-aufraeumen.md
spec_sha256: e59524f04a510067e50c5ea3a4b9ebe0beebcb8081363cd916970f7141903e19
spec_frozen_sha256: 4b56d9566d8138667a797335322924e3128f45a8de9304bbadaeac90ea6a4a33
---

# PO-Briefing: plugin-cleanup-1664

- **Spec:** docs/specs/chore-1664-plugin-aufraeumen.md
- **Issue:** #1664
- **Erstellt:** 2026-12-26

## Was gebaut wird

Ein stündlicher Hintergrunddienst löscht auf den Macs veraltete Plugin-Fassungen und alte Papierkorb-Kopien selbstständig.

## Sichtbare Änderung

- **Heute:** Alte Plugin-Fassungen und der Plugin-Papierkorb wachsen unbegrenzt, auf dem iMac zuletzt auf etwa 22 GB.
- **Danach:** Fassungen, die seit über 24 Stunden abgelöst sind, und Papierkorb-Einträge über 24 Stunden verschwinden von selbst. Die drei neuesten Fassungen bleiben immer. Das Protokoll liegt unter den Benutzer-Logs.
- **Was wegfällt oder schlechter wird:** Alte Fassungen und Papierkorb-Kopien sind nach 24 Stunden unwiederbringlich weg. Fassungen laufender Sitzungen und Git-Stände mit ungesicherter Arbeit bleiben.

## Definition of Done

Der Dienst läuft auf dem iMac, und an zwei aufeinanderfolgenden Tagen enthält der Papierkorb nur Einträge der letzten 24 Stunden.

## Wie geprüft wird

Automatische Tests mit Attrappen belegen Löschregeln und Installer; die Wirkung auf dem echten iMac zeigt erst die spätere Messung.

## Kritische Anmerkungen

- Das Issue konnte nicht neu gelesen werden; der Abgleich stützt sich auf die Spec und das bisherige Briefing.
- Fassungen tagelang laufender Sitzungen bleiben liegen; der Dienst meldet sie nur, löscht sie nicht.
- Die letzte Anforderung (Messung über zwei Tage) ist nur manuell prüfbar, nicht automatisch.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
