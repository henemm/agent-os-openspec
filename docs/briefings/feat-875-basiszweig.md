---
spec_file: docs/specs/feat-875-basiszweig.md
spec_sha256: a1d96d2c6b5d952d2f90cd2ff865d8da0806013b2ff0a46f2fee9bac6db50cad
spec_frozen_sha256: a8d8406f8ff72f5196edf284720fe3dc3fbe3da97b5fd76b533793e227dfe8b0
---

# PO-Briefing: feat-875-basiszweig

- **Spec:** docs/specs/feat-875-basiszweig.md
- **Issue:** #875
- **Erstellt:** 2026-12-11

## Was gebaut wird

Jeder Workflow bekommt einen eigenen Basiszweig, gegen den die Commit-Sperre prüft; ohne Angabe bleibt es origin/main.

## Definition of Done

Ein Workflow mit gesetztem Basiszweig committet, solange er nicht dahinter liegt; sonst blockiert er mit richtigem Zweignamen, ebenso bei fehlendem Zweig.

## Wie geprüft wird

Automatische Tests belegen alle zwölf Kriterien samt Regressionslauf; das Verhalten im echten Nachbarprojekt nach dem Plugin-Update wird nicht geprüft.

## Kritische Anmerkungen

- Zwischenzustand: Versand, Prüf- und Deploy-Schritte nutzen weiter origin/main, bis Folge-Issue #876 umgesetzt ist.
- Offline und nie geladener Basiszweig blockiert Commits bewusst.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
