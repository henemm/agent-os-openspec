---
spec_file: docs/specs/fix-756-kette-reisst.md
spec_sha256: 6b2fa4871b20df9fcbfb3cde89b28a7aef937de78f1849fa4be4a204739610f6
spec_frozen_sha256: b701be65b56c5ddee2fe370867f68831fbe78bd5704b4f279ae6a0fabf7cd0e5
---

# PO-Briefing: fix-756-kette-reisst

- **Spec:** docs/specs/fix-756-kette-reisst.md
- **Issue:** #756
- **Erstellt:** 2026-12-06

## Was gebaut wird

Eine Auftragskette läuft zuverlässig weiter: Hilfsagenten starten keine Sitzungen mehr, und aktive Sitzungen werden nicht versehentlich geschlossen.

## Definition of Done

Ein Testauftrag mit zwei Phasen-Übergaben startet automatisch das nächste Issue, ohne dass eine laufende Sitzung geschlossen wird.

## Wie geprüft wird

Automatische Tests mit Attrappe statt echtem Arbeitsbereich belegen jede Anforderung und die ganze Kette; ein Echtlauf mit dem echten Programm fehlt.

## Kritische Anmerkungen

- Hilfsagenten werden nur an einer Kennung erkannt, belegt nur für einen Agententyp; Spec nennt das als Leitplanke gegen Versehen.
- Fällt die Arbeitsbereich-Abfrage kurz aus, bleibt ein alter Tab offen; bewusst akzeptiert, nachträglich schliessbar.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
