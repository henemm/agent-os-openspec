---
spec_file: docs/specs/fast/dirigent-abnahme-915.md
spec_sha256: 87556e0a41d7aa5f88f3e3deef66ca82ff7d9648f34d30b3e4961bc88e07d4c8
spec_frozen_sha256: 5b4b92358f46281db6c7dbb68886aa5d6a47fe5c06b515fdaf439015f78f2f38
---

# PO-Briefing: dirigent-abnahme-915

- **Spec:** docs/specs/fast/dirigent-abnahme-915.md
- **Issue:** #915
- **Erstellt:** 2026-12-15

## Was gebaut wird

Jedes geschlossene Issue wird von einer frischen Sitzung gegen sein eigentliches Ziel geprüft, bevor es als fertig zählt.

## Definition of Done

Seitenleiste zeigt ◆, ✓ und ❗ am echten Issue, und das Server-Protokoll belegt unter Cron eine Abnahme samt Kommentar.

## Wie geprüft wird

Automatische Tests mit Attrappen prüfen alle Abläufe; ob die Abnahme am echten Server wirkt, zeigt nur der Echtlauf.

## Kritische Anmerkungen

- Abweichung: Issues ohne verknüpften Änderungsantrag werden nicht automatisch „nicht erreicht", sondern der Sitzung überlassen; Issue verlangte Wiederöffnung.
- Zusatz: „Not planned"-Schließungen und schon geschlossene Altfälle werden nie abgenommen; das stand nicht im Ticket.

## Freigabe-Frage

Darf ein Issue ohne verknüpften Änderungsantrag sowie „not planned" und Altbestand von der automatischen Abnahme ausgenommen werden?

## Ampel

Ampel: rot
