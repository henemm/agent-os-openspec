---
spec_file: docs/specs/fast/kontext-attach-selbst.md
spec_sha256: dccf8b32f3ae05fb02963df9277c53c7d57f941ce21d5e6ec9341613672e246e
spec_frozen_sha256: 1b139b854b337724e15088b5a658e58f8142bf2a5dedd75c28c5a59932ca036b
---

# PO-Briefing: kontext-attach-selbst

- **Spec:** docs/specs/fast/kontext-attach-selbst.md
- **Issue:** #1178
- **Erstellt:** 2026-12-19

## Was gebaut wird

Das Selbst-Leeren erkennt eine leere Eingabezeile samt grauem Vorschlag richtig und startet nicht mehr endlos Ersatzsitzungen.

## Definition of Done

Eine Wegwerf-Sitzung leert sich selbst und arbeitet weiter, Text des PO bleibt stehen, und das ist auf MacBook Pro und iMac belegt.

## Wie geprüft wird

Automatische Tests mit nachgebautem Werkzeug belegen alle drei Kriterien; der Betrieb auf beiden Rechnern wird nur per Echtlauf abgenommen.

## Kritische Anmerkungen

- Ein Leitstand ohne Workflow und die Obergrenze „höchstens eine Ersatzsitzung je Auftrag" sind nur über die Ersatzsitzungs-Regel abgedeckt, nicht ausdrücklich getestet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
