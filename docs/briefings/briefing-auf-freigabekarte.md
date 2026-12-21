---
spec_file: docs/specs/fast/briefing-auf-freigabekarte.md
spec_sha256: 6d9adde6c7b91b59dfaf8c4ba586e41ff605e19643a9cb4052b701c848cf5a3c
spec_frozen_sha256: 101d8bdb45a63dce0d62e6fc499881e6829325f9b5aa9bd7b3fce1dcc31ccd5b
---

# PO-Briefing: briefing-auf-freigabekarte

- **Spec:** docs/specs/fast/briefing-auf-freigabekarte.md
- **Issue:** #1344
- **Erstellt:** 2026-12-21

## Was gebaut wird

Die Freigabe-Karte im Cockpit zeigt dir vor dem Freigeben eine Zusammenfassung des Briefings.

## Sichtbare Änderung

- **Heute:** Die Karte zur Freigabe einer Anforderung zeigt nur Titel und Knopf.
- **Danach:** Über dem Knopf stehen „Was gebaut wird“, gegebenenfalls „Sichtbare Änderung“, „Fertig, wenn“ und „Bedenken“. „Ganzes Briefing zeigen“ öffnet den vollen Text, „Nur Zusammenfassung“ führt zurück. Ist das Briefing nicht lesbar, erklärt ein Satz warum, und du kannst trotzdem freigeben.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Beim Freigeben steht die Briefing-Zusammenfassung auf der Karte, und die neue Version läuft auf dem MacBook Pro.

## Wie geprüft wird

Automatische Tests prüfen Datenweg und Karteninhalt; wie die Karte am Bildschirm aussieht, ist damit nicht belegt.

## Kritische Anmerkungen

- Die Kurzfassung zeigt weder Freigabe-Frage noch Ampel; beides siehst du erst im ganzen Briefing.
- Nicht geregelt: Warnt die Karte, wenn die Anforderung nach dem Briefing geändert wurde?
- Den echten Anblick prüft womöglich niemand: Ein Fensterbeleg entsteht nur bei entsperrtem iMac.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
