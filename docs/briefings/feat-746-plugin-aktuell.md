---
spec_file: docs/specs/feat-746-plugin-aktuell.md
spec_sha256: 265524f5ffcc5ddeed5e785d236fded9e65a481734a0b939129b2de4740a2621
spec_frozen_sha256: 62a11a5d1a29bd8a11c86af835e9c9e9cb2e8b276c57a80c73b3c75d37750c2a
---

# PO-Briefing: feat-746-plugin-aktuell

- **Spec:** docs/specs/feat-746-plugin-aktuell.md
- **Issue:** #746
- **Erstellt:** 2026-12-05

## Was gebaut wird

Nach jeder neuen Plugin-Version aktualisieren sich alle Installationen und ruhende Sitzungen auf Server und iMac selbstständig.

## Definition of Done

Nach einer Auslieferung laufen ruhende Sitzungen ohne Zutun auf der neuen Version, arbeitende oder tippende Sitzungen bleiben unberührt, abschaltbar per Einstellung.

## Wie geprüft wird

Automatische Tests mit Attrappen belegen jede Anforderung; ein echter Durchlauf mit lebendem herdr und zweitem Rechner ist nur manuell möglich.

## Kritische Anmerkungen

- Restrisiko: Tippst du genau in der Sekunde vor dem Senden, vermischt sich dein Text mit dem Befehl. Dokumentiert, nicht ausschließbar.
- MacBooks sind nicht ausdrücklich abgedeckt; nur in herdr eingetragene Rechner werden erreicht, Cloud-Sitzungen bekommen nur einen Hinweis.
- Zusätzlich eingebaut: stündliche Nachschau beim Sitzungsstart und Aufräumen alter Installationseinträge mit Sicherung, abschaltbar.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
